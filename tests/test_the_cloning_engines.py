"""
The engines that clone, and the dials they do and do not have.

Neither test here loads a model: the arithmetic that maps a document's words
— "cheerful", "high" — onto an engine's dial is where the mistakes live, and
it is pure. A hallucinated intensity arriving as ``999`` and coming back as a
scream is the failure these clamps exist for.

These checks arrived with the engines, from the package that used to carry
them.

Author
------
Warith HARCHAOUI — https://linkedin.com/in/warith-harchaoui/
"""

from __future__ import annotations

import asyncio

import pytest

from speaker_helper.backends.audio8 import Audio8Engine, Qwen3TTSEngine, VoxCPM2Engine, resample
from speaker_helper.backends.chatterbox import (
    EMOTION_EXAGGERATION_BASE,
    PACE_CFG_WEIGHT,
    ChatterboxEngine,
    emotion_to_exaggeration,
)
from speaker_helper.backends.openvoice import EMOTION_STYLE, OpenVoiceEngine
from speaker_helper.cloning import DEFAULT_CLONE_NAME
from speaker_helper.config import Settings

# ── Chatterbox: emotion and intensity onto one dial ────────────────────────


def test_neutral_at_half_intensity_is_the_base() -> None:
    """0.5 means "use the base", not "halve it"."""
    assert emotion_to_exaggeration("neutral", 0.5) == pytest.approx(0.5)


def test_intensity_moves_the_dial_monotonically() -> None:
    """A dial that does not order its own inputs is not a dial."""
    low = emotion_to_exaggeration("cheerful", 0.0)
    mid = emotion_to_exaggeration("cheerful", 0.5)
    high = emotion_to_exaggeration("cheerful", 1.0)
    assert low < mid < high
    assert 0.0 <= low <= 2.0 and 0.0 <= high <= 2.0


def test_an_unknown_emotion_reads_as_neutral_rather_than_failing() -> None:
    """A document may ask for a mood this model has never heard of."""
    assert emotion_to_exaggeration("nope", 0.5) == pytest.approx(0.5)


def test_an_impossible_intensity_is_clamped_not_obeyed() -> None:
    """The input that arrives as 999 and comes back as a scream."""
    assert 0.0 <= emotion_to_exaggeration("angry", 999.0) <= 2.0
    assert 0.0 <= emotion_to_exaggeration("sad", -40.0) <= 2.0


def test_every_base_sits_inside_the_dials_range() -> None:
    """A base outside 0–2 would clamp for every intensity, silently flattening it."""
    for emotion, base in EMOTION_EXAGGERATION_BASE.items():
        assert 0.0 <= base <= 2.0, emotion


def test_the_pace_weights_order_the_way_the_names_do() -> None:
    """Slow reading wants stability; fast can afford variation."""
    assert PACE_CFG_WEIGHT["slow"] > PACE_CFG_WEIGHT["normal"] > PACE_CFG_WEIGHT["fast"]


# ── OpenVoice: emotions it knows, and the ones it does not ─────────────────


def test_an_unmapped_emotion_becomes_the_default_style() -> None:
    """Failing on an unknown mood would make the document's vocabulary brittle."""
    assert EMOTION_STYLE.get("not-a-mood", "default") == "default"


def test_the_neutral_emotion_maps_to_the_default_style() -> None:
    """Otherwise every ordinary sentence would carry a style it never asked for."""
    assert EMOTION_STYLE["neutral"] == "default"


# ── Both: cloning needs a reference, and says so ───────────────────────────


@pytest.mark.parametrize(
    "engine_class", [ChatterboxEngine, OpenVoiceEngine, Audio8Engine, Qwen3TTSEngine, VoxCPM2Engine]
)
def test_cloning_with_no_sample_is_refused(engine_class: type) -> None:
    """An empty clone would silently fall back to the default speaker.

    Which sounds like the model ignoring the request, rather than like a call
    that was missing its argument.
    """
    engine = engine_class(Settings())
    with pytest.raises(ValueError, match="at least one reference"):
        asyncio.run(engine.clone_voice("someone", []))


@pytest.mark.parametrize(
    "engine_class", [ChatterboxEngine, OpenVoiceEngine, Audio8Engine, Qwen3TTSEngine, VoxCPM2Engine]
)
def test_health_names_what_is_missing_without_loading_a_model(engine_class: type) -> None:
    """A probe that pays for torch is not a probe."""
    report = asyncio.run(engine_class(Settings()).health())
    assert report["status"] in {"ok", "unavailable"}
    if report["status"] == "unavailable":
        assert report["fix"]


def test_chatterbox_refuses_empty_text_before_loading_a_model() -> None:
    """Empty input is refused here, because upstream does something worse.

    ``chatterbox.mtl_tts.punc_norm("")`` does not raise — it SUBSTITUTES the
    English sentence "You need to add some text for me to talk.", which the
    model then speaks. Emitting an unrequested English sentence in the middle
    of a French narration is worse than a crash: it sounds deliberate. The
    refusal matches the kyutai backend's, so the surfaces behave alike, and it
    happens before any weights are touched.
    """
    engine = ChatterboxEngine(Settings.from_mapping({"backend": "chatterbox", "language": "fr"}))
    for blank in ("", "   ", "\n\t "):
        with pytest.raises(ValueError, match="empty"):
            asyncio.run(engine.synthesize(blank))


# ── Chatterbox: what the catalogue says about the voice that will speak ────


def test_chatterbox_lists_the_bundled_reference_as_female() -> None:
    """The listed voice must carry the gender the engine actually guarantees.

    ``ChatterboxEngine.__init__`` deliberately falls back to the bundled
    CC BY 4.0 reference rather than the model's own speaker, because "a female
    voice in every language" is a contract this engine keeps and the model card
    promises nothing about its built-in speaker. That guarantee was invisible:
    the catalogue answered ``default`` with a blank gender, so anyone choosing a
    narrator from ``voices`` — the CLI, the GUI, an agent reading the HTTP API —
    saw an engine with no female voice and reached for another one.

    The gender is the assertion; the id and provenance travel with it because
    CC BY 4.0 asks for attribution wherever the voice is named.
    """
    engine = ChatterboxEngine(Settings.from_mapping({"backend": "chatterbox", "language": "en"}))
    listing = asyncio.run(engine.list_voices())

    assert listing.engine == "chatterbox"
    assert listing.voices, "chatterbox must name the voice it will clone"
    female = [v for v in listing.voices if v.gender == "female"]
    assert female, f"no female voice listed: {[(v.voice_id, v.gender) for v in listing.voices]}"
    assert female[0].voice_id == DEFAULT_CLONE_NAME
    assert "CC BY 4.0" in female[0].name


def test_chatterbox_does_not_claim_a_gender_for_somebody_elses_recording() -> None:
    """A custom ``voice_sample`` is reported, and its gender is left unstated.

    Guessing it would be worse than the blank the dataclass already means:
    whoever supplied the recording is the one who knows, and a wrong label is
    harder to notice than a missing one.
    """
    engine = ChatterboxEngine(
        Settings.from_mapping(
            {
                "backend": "chatterbox",
                "language": "en",
                "voice_sample": "/path/to/somebody-else.wav",
            }
        )
    )
    listing = asyncio.run(engine.list_voices())

    assert listing.voices
    assert listing.voices[0].gender == ""
    assert "somebody-else" in listing.voices[0].voice_id


# ── Audio8: always a reference, and the output at the suite's rate ─────────


def test_audio8_clones_the_bundled_female_reference_when_none_is_given() -> None:
    """Without a reference the model's own speaker measured male (F0 139 Hz).

    So "no voice configured" must mean the bundled female reference, never the
    model's default — and the catalogue must say so, as chatterbox's does.
    """
    engine = Audio8Engine(Settings.from_mapping({"backend": "audio8", "language": "fr"}))
    listing = asyncio.run(engine.list_voices())

    assert listing.engine == "audio8"
    assert [(v.voice_id, v.gender) for v in listing.voices] == [(DEFAULT_CLONE_NAME, "female")]


def test_audio8_finds_the_bundled_transcript_without_asr() -> None:
    """Audio8 needs the exact transcript of its reference; the bundle has one."""
    from speaker_helper.backends.audio8 import reference_transcript
    from speaker_helper.cloning import DEFAULT_CLONE_AUDIO, default_reference_text

    assert reference_transcript(DEFAULT_CLONE_AUDIO, language="fr") == default_reference_text()


def test_audio8_refuses_empty_text_before_loading_a_model() -> None:
    """Same refusal as the other backends, before any weights are touched."""
    engine = Audio8Engine(Settings.from_mapping({"backend": "audio8", "language": "fr"}))
    with pytest.raises(ValueError, match="empty"):
        asyncio.run(engine.synthesize("  "))


def test_audio8_resampling_keeps_duration_and_pitch() -> None:
    """44.1 kHz in, 24 kHz out: same length in seconds, same tone frequency.

    A wrong rate here would not sound broken on its own; it would shift every
    narration cue after the first segment.
    """
    import numpy as np

    t = np.arange(44_100) / 44_100
    tone = np.sin(2 * np.pi * 440.0 * t)
    out = resample(tone, 44_100, 24_000)

    assert out.shape == (24_000,)
    peak_hz = np.argmax(np.abs(np.fft.rfft(out))) * 24_000 / out.size
    assert peak_hz == pytest.approx(440.0, abs=1.0)
    assert np.max(np.abs(out)) == pytest.approx(1.0, abs=0.01)


def test_qwen3tts_shares_the_contract_under_its_own_name() -> None:
    """Same female default and transcript rule, its own name and knobs."""
    engine = Qwen3TTSEngine(Settings.from_mapping({"backend": "qwen3tts", "language": "fr"}))
    listing = asyncio.run(engine.list_voices())
    assert listing.engine == "qwen3tts"
    assert [(v.voice_id, v.gender) for v in listing.voices] == [(DEFAULT_CLONE_NAME, "female")]
    assert asyncio.run(engine.health())["engine"] == "qwen3tts"


def test_qwen3tts_names_the_language_and_sends_only_the_knobs_set() -> None:
    """Qwen3 wants "french", not "fr"; unset sampling knobs stay the model's."""
    engine = Qwen3TTSEngine(
        Settings.from_mapping({"backend": "qwen3tts", "qwen3tts": {"temperature": 0.5}})
    )
    assert engine._language_kwargs("fr") == {"lang_code": "french"}
    assert engine._language_kwargs("xx") == {"lang_code": "auto"}
    assert engine._sampling == {"temperature": 0.5, "seed": 0}


def test_voxcpm2_shares_the_contract_under_its_own_name() -> None:
    """Same female default, its own name, health without loading the model."""
    engine = VoxCPM2Engine(Settings.from_mapping({"backend": "voxcpm2", "language": "fr"}))
    listing = asyncio.run(engine.list_voices())
    assert listing.engine == "voxcpm2"
    assert [(v.voice_id, v.gender) for v in listing.voices] == [(DEFAULT_CLONE_NAME, "female")]
    assert asyncio.run(engine.health())["engine"] == "voxcpm2"


def test_voxcpm2_sends_only_its_own_knobs_and_the_described_voice() -> None:
    """No temperature/top_p (the model has none); instruct travels as is."""
    engine = VoxCPM2Engine(
        Settings.from_mapping(
            {
                "backend": "voxcpm2",
                "voxcpm2": {"instruct": " Une voix chaleureuse ", "cfg_value": 2.5},
            }
        )
    )
    assert engine._sampling == {"cfg_value": 2.5, "instruct": "Une voix chaleureuse", "seed": 0}
    assert engine._language_kwargs("fr") == {}


def test_voxcpm2_clones_without_looking_up_a_transcript(tmp_path, monkeypatch) -> None:
    """The model ignores ref_text, so no ASR runs and an empty one is sent."""
    import numpy as np

    import speaker_helper.backends.audio8 as audio8

    reference = tmp_path / "someone.wav"
    reference.write_bytes(b"RIFF")
    sent: dict = {}

    class FakeImpl:
        sample_rate = 48_000

        def generate(self, text, ref_audio, ref_text, **kw):
            sent.update(text=text, ref_audio=ref_audio, ref_text=ref_text, **kw)
            return np.zeros(4_800, dtype=np.float32), 7

    def no_asr(*args, **kwargs):
        raise AssertionError("voxcpm2 must not fetch a transcript")

    monkeypatch.setattr(audio8, "reference_transcript", no_asr)
    engine = VoxCPM2Engine(Settings.from_mapping({"backend": "voxcpm2", "language": "fr"}))
    engine._impl = FakeImpl()
    result = asyncio.run(engine.synthesize("Bonjour.", voice=str(reference)))
    assert sent["ref_text"] == ""
    assert sent["ref_audio"] == str(reference)
    assert result.sample_rate == 24_000
    assert result.duration_s == pytest.approx(0.1)


def test_voxcpm2_says_the_segment_dials_in_words() -> None:
    """Emotion, intensity and pace become style words; neutral adds nothing."""
    from speaker_helper.backends.audio8 import voxcpm2_style

    assert voxcpm2_style() == ""
    assert voxcpm2_style("neutral", "high", 1.0) == ""
    assert voxcpm2_style("sad", "low", 0.85) == "slower pace, slightly sad, subdued tone"
    assert voxcpm2_style("angry", "0.9") == "very angry tone"
    assert voxcpm2_style("unknown-tag", "high", 1.15) == "faster pace"


def test_voxcpm2_appends_the_style_to_the_described_voice(monkeypatch) -> None:
    """The configured instruct comes first; a neutral segment sends it alone."""
    import speaker_helper.backends.audio8 as audio8

    engine = VoxCPM2Engine(
        Settings.from_mapping({"backend": "voxcpm2", "voxcpm2": {"instruct": "A young woman"}})
    )
    calls: list = []

    async def render(text, *, language, voice, call=None):
        calls.append(call)

    monkeypatch.setattr(engine, "_render", render)
    asyncio.run(engine.synthesize("Bonjour.", emotion="cheerful", intensity="high"))
    asyncio.run(engine.synthesize("Bonjour."))
    assert calls == [{"instruct": "A young woman, very cheerful tone"}, None]
    assert "speed" in audio8.VoxCPM2Engine.synthesize.__kwdefaults__
