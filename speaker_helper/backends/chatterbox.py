"""
Chatterbox: a voice library, an emotion dial, and cloning from a sample.

Module summary
--------------
Where :mod:`~speaker_helper.backends.kokoro` reads with one of 54 fixed
voices, Chatterbox renders from a reference recording and takes an
*exaggeration* dial that maps well onto what a document means by "say this
cheerfully". It is the backend to reach for when the request is "sound like
this person" or "sound like you mean it", and the wrong one for "read me this
article" — it pulls torch, and a reader who wants a page read aloud should not
have to install a deep-learning stack to get it.

Three variants, one backend
---------------------------
Since ``chatterbox-tts`` 0.1.7 the one distribution ships three models, and
``settings.chatterbox["variant"]`` picks among them:

* ``"turbo"`` — the 2025-12 Turbo model: faster, the most lively English of
  the shippable open models (the 2026-10 survey's English pick — see
  ``STUDY.md`` on the ``research`` branch). English only.
* ``"multilingual"`` — 23 languages including French. The quality is honest
  rather than native (the survey records 6–8% French CER), and the router
  sends offline French here anyway: not on those numbers, which still favour
  ``kyutai``, but on the owner's ratified choice of 2026-10-28
  (``router.OFFLINE_RATIFIED_ENGINE``, STUDY.md §8 ter). It is also the
  variant every non-English language gets.
* ``"base"`` — the original English model, kept for continuity.
* ``"auto"`` (default) — Turbo for English, Multilingual for anything else,
  base when a chosen variant is missing from the installed package.

Two dials, and what they are for
--------------------------------
``exaggeration`` (0–2, neutral at 0.5) carries emotion. ``cfg_weight`` carries
stability: higher is more predictable, lower lets the model vary. They are
driven from the segment's ``emotion``/``intensity`` and ``pace`` respectively,
because those are the words a document uses — a float in a config file says
nothing about why it is that value.

Author
------
Warith HARCHAOUI — https://linkedin.com/in/warith-harchaoui
"""

from __future__ import annotations

import asyncio
import importlib
import logging
import threading
import time
from pathlib import Path
from typing import Any

from speaker_helper.config import Settings
from speaker_helper.types import AudioResult, Voice, VoiceList, VoiceSample

logger = logging.getLogger(__name__)

#: ChatterboxTTS's native sample rate (24 kHz mono) — the same as Kokoro's,
#: which is why a narration can mix engines without resampling.
SAMPLE_RATE_HZ: int = 24_000

#: ``emotion`` → the neutral-relative base of the exaggeration dial. 0.5 is
#: ordinary conversational delivery; the intensity scales the distance from it.
EMOTION_EXAGGERATION_BASE: dict[str, float] = {
    "neutral": 0.50,
    "cheerful": 0.80,
    "sad": 0.35,
    "cautious": 0.45,
    "enthusiastic": 1.00,
    "contemplative": 0.40,
    "warm": 0.65,
    "calm": 0.40,
    "angry": 1.20,
    "whispering": 0.20,
    "friendly": 0.70,
    "terrified": 1.10,
}

#: ``pace`` → ``cfg_weight``. Higher is more stable and predictable, lower
#: more expressive. Slow reading wants stability; fast reading can afford
#: variation without sounding careless.
PACE_CFG_WEIGHT: dict[str, float] = {"slow": 0.7, "normal": 0.5, "fast": 0.3}

#: The trailing-artifact guard (see :func:`trailing_artifact_start`) reads the
#: take in 20 ms frames. A frame is *voiced* when it is louder than -45 dBFS
#: and its autocorrelation peaks at 0.6 or more between 70 and 400 Hz, the
#: range of a speaking voice's fundamental. A *gap* is 100 ms below -55 dBFS.
TAIL_FRAME_S: float = 0.020
TAIL_VOICED_DB: float = -45.0
TAIL_VOICED_PERIODICITY: float = 0.6
TAIL_GAP_DB: float = -55.0
TAIL_GAP_S: float = 0.100


def _periodicity(frame: Any, sample_rate_hz: int) -> float:
    """Highest normalised autocorrelation at a voice's pitch lag, 0 to 1."""
    import numpy as np

    centred = frame - frame.mean()
    energy = float((centred * centred).sum())
    if energy < 1e-12:
        return 0.0
    ac = np.correlate(centred, centred, "full")[len(centred) - 1 :] / energy
    return float(ac[int(sample_rate_hz / 400) : int(sample_rate_hz / 70)].max())


def trailing_artifact_start(samples: Any, sample_rate_hz: int) -> int | None:
    """Where the noise the model appends after the last word begins, if any.

    The multilingual model, which serves French, sometimes keeps generating
    after the sentence is said: the voice stops, a true silence follows, then
    a second or so of clicks or a rising breath with no voice in it. Measured
    2026-11-06 on a French launch film: three takes out of eleven, tails of
    0.31, 1.08 and 1.19 s; none of the eleven English (Turbo) takes.

    The rule keys on the voice, not the level, because the noise is as loud as
    speech (-24 dBFS). After the last voiced frame, the first 100 ms gap that
    is followed by anything audible marks the cut, placed at the end of the
    gap so the word keeps its natural release. A take with no such gap, or
    whose gap is followed only by silence, is returned untouched (``None``).
    A final unvoiced consonant is safe: it is joined to its vowel, never
    separated from it by 100 ms of silence.
    """
    import numpy as np

    n = int(sample_rate_hz * TAIL_FRAME_S)
    frames = [samples[i * n : (i + 1) * n] for i in range(len(samples) // n)]
    db = [20 * np.log10(np.sqrt(float((f * f).mean())) + 1e-9) for f in frames]
    voiced = [
        d > TAIL_VOICED_DB and _periodicity(f, sample_rate_hz) >= TAIL_VOICED_PERIODICITY
        for f, d in zip(frames, db, strict=True)
    ]
    if not any(voiced):
        return None
    last = max(i for i, v in enumerate(voiced) if v)
    need = int(round(TAIL_GAP_S / TAIL_FRAME_S))
    run = 0
    for i in range(last + 1, len(frames)):
        run = run + 1 if db[i] < TAIL_GAP_DB else 0
        if run >= need:
            return (i + 1) * n if any(d >= TAIL_GAP_DB for d in db[i + 1 :]) else None
    return None


#: Frames kept after the one where the model's attention reaches the end of the
#: text. One speech token is 40 ms; the last word has stopped 150 to 200 ms
#: before that frame (measured 2026-11-06), so one more frame is pure margin.
END_OF_TEXT_MARGIN_FRAMES: int = 1

_analyzers = threading.local()


def _spy_on_alignment() -> None:
    """Keep a handle on each multilingual alignment analyzer, per thread.

    ``T3.inference`` builds a fresh ``AlignmentStreamAnalyzer`` on every call
    and drops it afterwards, with the whole alignment matrix inside. Wrapping
    its constructor, once, is the only way to read that matrix without
    patching the package. The handle is thread-local because ``synthesize``
    runs ``generate`` in a worker thread.
    """
    try:
        from chatterbox.models.t3.inference import alignment_stream_analyzer as asa
    except ImportError:
        return
    cls = asa.AlignmentStreamAnalyzer
    if getattr(cls, "_speaker_helper_spy", False):
        return
    init = cls.__init__

    def __init__(self: Any, *args: Any, **kwargs: Any) -> None:
        init(self, *args, **kwargs)
        _analyzers.current = self

    cls.__init__ = __init__
    cls._speaker_helper_spy = True


def end_of_text_frame(alignment: Any, completed_at: int | None) -> int | None:
    """The speech frame at which the model has finished saying the text.

    The multilingual model never stops by itself in French: on 2026-11-06 all
    eleven lines of a launch film ended on upstream's forced stop
    (``long_tail``), and everything generated between the end of the text and
    that stop stays in the audio — silence, a breath, or a sung "aaah" as loud
    as the voice. Upstream's own alignment says where the text ends: the text
    is framed by a start and an end token, and the frame whose attention first
    settles on the end token (two frames in a row, the map is noisy) is the
    one after the last word. Returns ``None`` when it never settles there.
    """
    positions = alignment.argmax(dim=1).tolist()
    last = alignment.shape[1] - 1
    for t in range(completed_at or 0, len(positions)):
        if positions[t] == last and (t + 1 == len(positions) or positions[t + 1] == last):
            return t
    return None


def check_install() -> int:
    """Return 0 when ``chatterbox`` is importable, 1 otherwise.

    Two module names are tried because the distribution has shipped under
    both; which one a given install exposes is not something a caller should
    have to know.
    """
    for name in ("chatterbox.tts", "chatterbox_tts"):
        try:
            importlib.import_module(name)
            return 0
        except ImportError:
            continue
    return 1


def emotion_to_exaggeration(emotion: str, intensity: float) -> float:
    """Map an ``emotion`` and an ``intensity`` onto the engine's dial.

    Clamped to ``[0, 2]`` so a hallucinated intensity from a model never blows
    the dial — the kind of input that arrives as ``2.7`` and comes back as a
    scream.

    Parameters
    ----------
    emotion : str
        A key of :data:`EMOTION_EXAGGERATION_BASE`; anything else is neutral.
    intensity : float
        ``0.0`` flat … ``1.0`` full effect. ``0.5`` means "use the base",
        below pulls towards neutral, above pushes past it.
    """
    base = EMOTION_EXAGGERATION_BASE.get(emotion, 0.50)
    offset = (intensity - 0.5) * 2.0  # -1 … +1
    if base >= 0.5:
        value = 0.5 + (base - 0.5) * (1.0 + offset)
    else:
        value = 0.5 - (0.5 - base) * (1.0 + offset)
    return max(0.0, min(2.0, value))


def _intensity_of(raw: str) -> float:
    """Read an intensity written as a number or as a word.

    Documents say "high"; configuration files say ``0.8``. Both arrive here.
    """
    try:
        return max(0.0, min(1.0, float(raw)))
    except (TypeError, ValueError):
        return {"low": 0.25, "medium": 0.5, "high": 0.85}.get(str(raw).lower(), 0.5)


def _pick_device() -> str:
    """Name the device the models load on: CPU unless told otherwise.

    Upstream ``from_pretrained`` keeps the device it is given and never looks
    for a better one. MPS was tried on an M2 Max (26 November 2026): 1.9 times
    faster on one French paragraph (2.6 s of compute per second of audio
    against 4.9 s), but over a whole article its memory grew by about 75 MB
    per sentence, and a single sentence once took the driver to 116 GB; the
    run filled the disk with swap and was killed three hours in. CPU stays the
    default until that is understood. ``SPEAKER_HELPER_CHATTERBOX_DEVICE``
    (``mps``, ``cuda``) opts in.
    """
    import os

    forced = os.environ.get("SPEAKER_HELPER_CHATTERBOX_DEVICE")
    if forced == "mps":
        os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
    return forced or "cpu"


class ChatterboxEngine:
    """The Chatterbox backend: cloning, and an emotion dial.

    Parameters
    ----------
    settings : Settings
        ``voice_sample`` names a reference recording to clone; without one the
        model's default speaker reads.
    """

    #: variant → (module, class) in the installed ``chatterbox`` package.
    #: ``base`` is also importable as ``chatterbox_tts`` on very old installs,
    #: which :meth:`_load` still tries last.
    VARIANT_CLASSES: dict[str, tuple[str, str]] = {
        "base": ("chatterbox.tts", "ChatterboxTTS"),
        "turbo": ("chatterbox.tts_turbo", "ChatterboxTurboTTS"),
        "multilingual": ("chatterbox.mtl_tts", "ChatterboxMultilingualTTS"),
    }

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        # One lazily-loaded model per variant: a narration can mix languages,
        # and reloading Turbo and Multilingual alternately would dominate it.
        self._models: dict[str, Any] = {}
        self._lock = asyncio.Lock()
        self._reference: Path | None = None
        raw = getattr(settings, "voice_sample", "") or ""
        if raw:
            self._reference = Path(raw)
        else:
            # No reference configured: default to the bundled female voice
            # (CC BY 4.0, see assets/ref-fr-female.NOTICE.md) rather than the
            # model's own default speaker. The project's contract is a female
            # voice in every language, and the built-in speaker's gender is
            # nothing the model card promises; cloning is this engine's native
            # operation, so the guarantee costs one bundled file. Point
            # ``voice_sample`` at any recording to choose a different voice.
            from speaker_helper.cloning import DEFAULT_CLONE_AUDIO

            if DEFAULT_CLONE_AUDIO.is_file():
                self._reference = DEFAULT_CLONE_AUDIO
        # "auto" (default) resolves per call from the language; anything else
        # pins the variant regardless of language.
        knobs = getattr(settings, "chatterbox", {}) or {}
        self._variant: str = str(knobs.get("variant") or "auto").lower()

    def _variant_for(self, language: str) -> str:
        """Which model variant serves ``language`` under the current knob.

        Parameters
        ----------
        language : str
            Bare ISO-639-1 code of the text about to be synthesised.

        Returns
        -------
        str
            ``"turbo"``, ``"multilingual"`` or ``"base"``.
        """
        if self._variant != "auto":
            return self._variant
        # Auto: English gets the lively Turbo model; anything else needs the
        # multilingual one (Turbo and base are English-only).
        return "turbo" if language.startswith("en") else "multilingual"

    async def _loaded(self, variant: str) -> Any:
        """The ``variant`` model, loaded once on first use (see KokoroEngine)."""
        if variant in self._models:
            return self._models[variant]
        async with self._lock:
            if variant not in self._models:
                self._models[variant] = await asyncio.to_thread(self._load, variant)
        return self._models[variant]

    def _load(self, variant: str) -> Any:
        """Build one Chatterbox model. Blocking; called in a thread.

        Parameters
        ----------
        variant : str
            A key of :data:`VARIANT_CLASSES`.

        Raises
        ------
        RuntimeError
            When the package is missing entirely, or too old to ship the
            requested variant (the message says which and how to fix it).
        """
        module_name, class_name = self.VARIANT_CLASSES.get(variant, self.VARIANT_CLASSES["base"])
        try:
            module = importlib.import_module(module_name)
            cls = getattr(module, class_name)
        except (ImportError, AttributeError):
            # The requested variant is not in this install. For `base` try the
            # historical distribution name before giving up; for the newer
            # variants name the actual fix (upgrade) rather than a bare error.
            if variant == "base":
                try:
                    module = importlib.import_module("chatterbox_tts")
                    cls = module.ChatterboxTTS
                except ImportError as exc:
                    raise RuntimeError(
                        "chatterbox-tts is not installed. Install it with:\n"
                        "    pip install 'speaker-helper[chatterbox]'"
                    ) from exc
            elif check_install() != 0:
                # Not installed at all: "upgrade it" sent the reader looking
                # for a version problem on a package they never had.
                raise RuntimeError(
                    "chatterbox-tts is not installed. Install it with:\n"
                    "    pip install 'speaker-helper[chatterbox]'"
                ) from None
            else:
                # `from None`: the ImportError behind this is an implementation
                # detail; the actionable story is "your install is too old".
                raise RuntimeError(
                    f"this chatterbox-tts install has no {variant!r} model; "
                    "upgrade it with:\n"
                    "    pip install -U 'speaker-helper[chatterbox]' chatterbox-tts"
                ) from None
        # Say which model actually answers. The variant is picked from the
        # language, not from config, so without this line nothing in a log or
        # an eval report distinguishes English (Turbo) from every other
        # language (Multilingual) — two different models behind one backend
        # name, and the owner's offline matrix treats them as distinct cells.
        device = _pick_device()
        logger.info("chatterbox: loading the %s model on %s", variant, device)
        return cls.from_pretrained(device=device)

    async def aclose(self) -> None:
        """Drop the models so torch can free them."""
        self._models.clear()

    async def synthesize(
        self,
        text: str,
        *,
        language: str | None = None,
        voice: str | None = None,
        speed: float = 1.0,
        emotion: str = "neutral",
        intensity: str = "",
    ) -> AudioResult:
        """Synthesise one piece of text.

        ``speed`` is read as a pace and turned into ``cfg_weight``: this model
        has no speed multiplier, and pretending otherwise by resampling the
        output would change the pitch along with the rate.
        """
        import numpy as np

        # Refuse an empty request here rather than letting it reach the model.
        # Upstream's `punc_norm("")` does not fail — it SUBSTITUTES the English
        # sentence "You need to add some text for me to talk.", which the model
        # then dutifully speaks. Silently emitting an English sentence nobody
        # asked for, in the middle of a French narration, is worse than a
        # crash: it is wrong output that sounds deliberate. Same refusal as the
        # kyutai backend, so the surfaces behave alike.
        if not text or not text.strip():
            raise ValueError("cannot synthesise empty text")

        # The variant is a per-call decision because a narration can mix
        # languages: English lines get Turbo, French ones Multilingual.
        base_lang = ((language or self._settings.language or "en").strip().lower()).split("-")[0]
        variant = self._variant_for(base_lang)
        model = await self._loaded(variant)
        pace = "slow" if speed < 0.95 else "fast" if speed > 1.05 else "normal"
        exaggeration = emotion_to_exaggeration(emotion, _intensity_of(intensity))

        # Assemble the per-variant keyword set. The three generate() methods
        # share text / audio_prompt_path but disagree on the rest:
        # * multilingual requires a `language_id`;
        # * turbo's neutral exaggeration is 0.0 (not base's 0.5) and its
        #   cfg_weight defaults to 0.0 — shift our dial onto its scale and
        #   leave its cfg alone rather than impose base's pacing trick.
        kwargs: dict[str, Any] = {
            "text": text,
            "audio_prompt_path": str(self._reference) if self._reference else None,
        }
        if variant == "multilingual":
            kwargs["language_id"] = base_lang
            kwargs["exaggeration"] = exaggeration
            kwargs["cfg_weight"] = PACE_CFG_WEIGHT.get(pace, 0.5)
        elif variant == "turbo":
            kwargs["exaggeration"] = max(0.0, exaggeration - 0.5)
            # Upstream dtype bug (chatterbox-tts 0.1.7): Turbo's prompt
            # loudness-normalisation goes through pyloudnorm, which returns
            # float64, and the s3 tokenizer then crashes multiplying it
            # against float32 mel filters ("expected m1 and m2 to have the
            # same dtype"). Disabling it keeps the prompt path float32; the
            # evaluation gate already watches output levels for anomalies.
            kwargs["norm_loudness"] = False
        else:
            kwargs["exaggeration"] = exaggeration
            kwargs["cfg_weight"] = PACE_CFG_WEIGHT.get(pace, 0.5)

        _spy_on_alignment()

        def generate() -> tuple[Any, Any]:
            _analyzers.current = None
            return model.generate(**kwargs), _analyzers.current

        started = time.perf_counter()
        try:
            wav, analyzer = await asyncio.to_thread(generate)
        except IndexError as exc:
            # Upstream bug, and one that lands squarely on this suite: the
            # alignment watchdog (`AlignmentStreamAnalyzer`) is instantiated
            # ONLY for the multilingual model — see `T3.inference`, guarded by
            # `if self.hp.is_multilingual` — which is exactly the variant
            # serving French and every non-English language here. On a text
            # that tokenises to about three tokens it has no alignment window
            # to reduce over and dies in `step()` with
            # "max(): Expected reduction dim 1 to have non-zero size".
            # Measured boundary (2026-10-28, chatterbox-tts 0.1.7): "Un." and
            # "A." (3 tokens) fail, "Oui." and "Non." (4) succeed. There is no
            # flag to disable the analyzer, so the least we owe a caller is an
            # error that names the cause instead of a torch reduction error
            # from four frames deep.
            raise RuntimeError(
                f"chatterbox {variant!r} could not synthesise {text!r}: upstream's "
                "multilingual alignment watchdog needs a slightly longer phrase "
                "(~4 tokens; 'Un.' fails where 'Oui.' succeeds). Group this "
                "fragment with its neighbour, or use a backend without the "
                "limitation."
            ) from exc
        compute_s = time.perf_counter() - started

        samples = np.clip(wav.squeeze().detach().cpu().numpy(), -1.0, 1.0)
        # What the model generated after the text was said: cut, never spoken.
        # The alignment says where the text ends; the take's own frames are
        # spread evenly over its samples.
        if analyzer is not None and analyzer.alignment.shape[0]:
            frame = end_of_text_frame(analyzer.alignment, analyzer.completed_at)
            if frame is not None:
                kept = (frame + 1 + END_OF_TEXT_MARGIN_FRAMES) / analyzer.alignment.shape[0]
                samples = samples[: int(len(samples) * min(1.0, kept))]
        # Noise left before that point, after a true silence: cut as well.
        cut = trailing_artifact_start(samples, SAMPLE_RATE_HZ)
        if cut is not None:
            samples = samples[:cut]
        pcm = (samples * 32_767).astype(np.int16)

        from speaker_helper.backends.kokoro import pcm_to_wav_bytes

        return AudioResult(
            wav_bytes=pcm_to_wav_bytes(pcm, SAMPLE_RATE_HZ),
            sample_rate=SAMPLE_RATE_HZ,
            duration_s=len(pcm) / float(SAMPLE_RATE_HZ),
            compute_s=compute_s,
            text=text,
            voice_id=voice or (self._reference.name if self._reference else "default"),
            language=language or self._settings.language,
        )

    async def list_voices(self, engine: str | None = None) -> VoiceList:
        """One entry: the reference this engine will actually clone.

        This engine has no catalogue to list — it renders by cloning. What it
        does have is a *current* reference, settled in :meth:`__init__`, and
        naming that is more useful than naming the abstraction. Returning an
        empty list would read as "not loaded yet"; returning a fake catalogue
        would be worse.

        The gender is the point. ``__init__`` falls back to the bundled female
        reference precisely so this engine keeps a female voice in every
        language, and reporting that as a blank left callers picking a narrator
        — the CLI, the GUI, an agent reading the HTTP API — with no way to see
        it. Provenance travels with the name because CC BY 4.0 asks for
        attribution wherever the voice is named.
        """
        from speaker_helper.cloning import DEFAULT_CLONE_AUDIO, DEFAULT_CLONE_NAME

        language = self._settings.language
        if self._reference is not None and self._reference == DEFAULT_CLONE_AUDIO:
            voice = Voice(
                voice_id=DEFAULT_CLONE_NAME,
                name="Bundled female reference — CML-TTS (CC BY 4.0)",
                language=language,
                gender="female",
                engine="chatterbox",
            )
        elif self._reference is not None:
            # Somebody else's recording. It is the voice that will speak, so it
            # is the voice to name; its gender is theirs to state and not ours
            # to infer, and a wrong label is harder to notice than a blank one.
            voice = Voice(
                voice_id=self._reference.stem,
                name=f"Cloned from {self._reference.name}",
                language=language,
                gender="",
                engine="chatterbox",
            )
        else:
            # The bundle is missing and nothing was configured, so the model's
            # own speaker reads — and its gender is nothing the model card
            # promises.
            voice = Voice(
                voice_id="default",
                name="Chatterbox default speaker",
                language=language,
                gender="",
                engine="chatterbox",
            )
        return VoiceList(engine="chatterbox", voices=[voice])

    async def health(self) -> dict:
        """Whether this engine could synthesise, without loading the model."""
        if check_install() != 0:
            return {
                "status": "unavailable",
                "engine": "chatterbox",
                "reason": "chatterbox-tts is not installed",
                "fix": "pip install 'speaker-helper[chatterbox]'",
            }
        return {
            "status": "ok",
            "engine": "chatterbox",
            "loaded": sorted(self._models),
            "variant": self._variant,
            "reference": str(self._reference) if self._reference else "",
            "sample_rate": SAMPLE_RATE_HZ,
        }

    async def clone_voice(
        self,
        name: str,
        samples: list[VoiceSample],
        *,
        language: str | None = None,
    ) -> str:
        """Adopt the first sample as the reference this engine renders from.

        There is no enrolment step and nothing to store on a server: the model
        conditions on the recording at generation time. So "cloning" here is
        remembering which file to pass, and the honest return value is the
        path rather than an invented voice id.
        """
        if not samples:
            raise ValueError("cloning needs at least one reference recording")
        first = samples[0]
        if isinstance(first.audio, str):
            self._reference = Path(first.audio)
        else:
            # An in-memory sample has to reach the model as a file: it takes a
            # path, not bytes. Written beside the cache rather than to a
            # temporary that a later generate() would find deleted.
            import os_helper as osh

            folder = osh.make_temporary_directory(prefix="speaker-helper-ref-")
            self._reference = Path(osh.join(folder, "reference.wav"))
            self._reference.write_bytes(first.read_bytes())
        return str(self._reference)
