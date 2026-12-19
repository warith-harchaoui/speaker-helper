"""
Heavy integration tests against the real engines and the real local LLM.

Every test here is marked ``slow`` and therefore **excluded from CI** (the
repository's pytest addopts run ``-m 'not slow'``): CI stays light, these run
on a developer machine that has the weights and the Ollama daemon. Each test
also *skips* — never fails — when its prerequisite is absent, so
``pytest -m slow`` degrades gracefully on a fresh checkout:

* kokoro: needs the ~340 MB ONNX weights already installed.
* kyutai: needs the ~3.4 GB model already in the Hugging Face cache (no test
  is allowed to download it).
* audio8: needs mlx-audio >= 0.6.4 on a Mac and the ~1.7 GB 4-bit MLX model
  already in the Hugging Face cache.
* the lexicon LLM tier: needs a running Ollama with the model
  ``best-engine-ai-helper`` resolves.

Run them with::

    pytest -m slow tests/test_real_engines_slow.py
"""

from __future__ import annotations

import asyncio
import importlib.util
from pathlib import Path

import pytest
import yaml

from speaker_helper.config import Settings

#: The Hugging Face cache directory a prior download would have populated.
_HF_HUB = Path.home() / ".cache" / "huggingface" / "hub"


def _kokoro_ready() -> bool:
    """Whether the kokoro ONNX weights are already on this machine."""
    try:
        from speaker_helper.backends.kokoro import model_paths

        return model_paths() is not None
    except Exception:  # noqa: BLE001 - any import/setup issue means "not ready"
        return False


def _kyutai_cached() -> bool:
    """Whether the kyutai model is already cached (tests never download it)."""
    if importlib.util.find_spec("moshi") is None:
        return False
    return (_HF_HUB / "models--kyutai--tts-1.6b-en_fr").exists()


def _chatterbox_cached() -> bool:
    """Whether the chatterbox weights are already cached (never downloaded here)."""
    if importlib.util.find_spec("chatterbox") is None:
        return False
    return (_HF_HUB / "models--ResembleAI--chatterbox").exists()


def _audio8_cached() -> bool:
    """Whether audio8 can run here without downloading anything."""
    from speaker_helper.backends.audio8 import check_install

    if check_install() != 0:
        return False
    return (_HF_HUB / "models--nativ-community--Audio8-TTS-Realistic-0.6b-4bit").exists()


def _llm_server_up() -> bool:
    """Whether the server best-engine-ai-helper points at lists a model."""
    try:
        from best_engine_ai_helper import server

        return bool(server.served_models())
    except Exception:  # noqa: BLE001 - server down, helper missing, ...
        return False


@pytest.mark.slow
@pytest.mark.skipif(not _kokoro_ready(), reason="kokoro weights not installed")
def test_kokoro_honours_lexicon_ipa_end_to_end(tmp_path: Path) -> None:
    """A lexicon IPA entry flows through phonemisation into real audio."""
    # A pronunciation the French G2P would not produce on its own, so the
    # splice is doing real work (not just reproducing the default phonemes).
    file = tmp_path / "lexicon.yaml"
    file.write_text(
        yaml.safe_dump({"entries": [{"word": "Grasse", "language": "fr", "ipa": "ɡʁas"}]}),
        encoding="utf-8",
    )
    from speaker_helper.backends.kokoro import KokoroEngine

    engine = KokoroEngine(
        Settings.from_mapping(
            {"backend": "kokoro", "language": "fr", "lexicon": {"path": str(file), "llm": False}}
        )
    )
    # The phonemisation step is where the splice happens — assert on it
    # directly (deterministic), then synthesise to prove the phonemes are
    # acceptable to the model.
    phonemes = engine._phonemise("Bienvenue à Grasse.", "fr-fr")
    assert "ɡʁas" in phonemes
    result = asyncio.run(engine.synthesize("Bienvenue à Grasse.", language="fr"))
    assert result.duration_s > 0.5
    assert result.voice_id == "ff_siwis"  # the French female default


@pytest.mark.slow
@pytest.mark.skipif(not _llm_server_up(), reason="no local LLM server")
def test_llm_respelling_against_the_real_model() -> None:
    """The real resolved model derives a usable respelling for an initialism."""
    from speaker_helper.lexicon import _llm_respelling

    # An initialism is the easiest derivation class; if the real stack cannot
    # do this one, the tier is effectively down and should be looked at.
    derived = _llm_respelling("RGPD", "fr")
    assert derived, "the local LLM returned nothing usable for 'RGPD'"
    # Letter-by-letter answers come back hyphenated or spaced; either way the
    # answer must differ from the raw initialism (speaking "RGPD" as a word
    # is the failure the lexicon exists to fix).
    assert derived.lower() != "rgpd"


@pytest.mark.slow
@pytest.mark.skipif(not _kyutai_cached(), reason="kyutai weights not in the HF cache")
def test_kyutai_speaks_french_with_the_female_default() -> None:
    """The kyutai backend synthesises French with the documented default voice."""
    from speaker_helper.backends.kyutai import DEFAULT_VOICE_BY_LANG, KyutaiEngine

    engine = KyutaiEngine(
        Settings.from_mapping(
            {"backend": "kyutai", "language": "fr", "lexicon": {"enabled": False}}
        )
    )
    result = asyncio.run(engine.synthesize("Bonjour, ceci est un essai.", language="fr"))
    # Real speech for a short sentence: non-trivial duration, the fixed mimi
    # rate, and the female French default actually used.
    assert result.duration_s > 0.8
    assert result.sample_rate == 24_000
    assert result.voice_id == DEFAULT_VOICE_BY_LANG["fr"]
    asyncio.run(engine.aclose())


@pytest.mark.slow
@pytest.mark.skipif(not _chatterbox_cached(), reason="chatterbox weights not in the HF cache")
def test_chatterbox_short_text_fails_with_a_diagnosis_not_a_torch_error() -> None:
    """A fragment too short for upstream's watchdog must fail legibly.

    `AlignmentStreamAnalyzer` is built ONLY for the multilingual model (see
    `T3.inference`, `if self.hp.is_multilingual`) — the exact variant serving
    French and every non-English language here. Below roughly four tokens it
    has no alignment window and dies in `step()` with "max(): Expected
    reduction dim 1 to have non-zero size", four frames deep in torch.
    Measured boundary (2026-10-28, chatterbox-tts 0.1.7): "Un." and "A."
    fail, "Oui." and "Non." succeed. Upstream exposes no flag to disable it,
    so the backend owes the caller an error that names the cause. This matters
    in production, not in theory: the sentence splitter emits "Un." as its own
    chunk, so any French narration containing a short sentence hits it.
    """
    from speaker_helper.backends.chatterbox import ChatterboxEngine

    engine = ChatterboxEngine(
        Settings.from_mapping(
            {"backend": "chatterbox", "language": "fr", "lexicon": {"enabled": False}}
        )
    )
    # The diagnosis names the engine, the text, and what to do about it.
    with pytest.raises(RuntimeError, match="alignment watchdog"):
        asyncio.run(engine.synthesize("Un.", language="fr"))
    # And the neighbouring length still works, so the guard is not over-broad.
    assert asyncio.run(engine.synthesize("Oui.", language="fr")).duration_s > 0.0


@pytest.mark.slow
@pytest.mark.skipif(not _audio8_cached(), reason="audio8 runtime or weights not available")
def test_audio8_speaks_french_in_the_bundled_female_voice() -> None:
    """A real French take, cloned from the bundled reference, at 24 kHz."""
    import io

    import numpy as np
    import soundfile as sf

    from speaker_helper.backends.audio8 import Audio8Engine

    engine = Audio8Engine(
        Settings.from_mapping(
            {"backend": "audio8", "language": "fr", "lexicon": {"enabled": False}}
        )
    )
    result = asyncio.run(engine.synthesize("Bonjour, ceci est un essai.", language="fr"))
    assert result.sample_rate == 24_000
    assert result.duration_s > 0.8
    assert result.voice_id == "ref-fr-female"
    samples, rate = sf.read(io.BytesIO(result.wav_bytes))
    assert rate == 24_000 and np.max(np.abs(samples)) > 0.05
    asyncio.run(engine.aclose())


def _ear_ready() -> bool:
    """True when the eardrum's phoneme recogniser can load without a download."""
    if importlib.util.find_spec("transformers") is None:
        return False
    from speaker_helper.eardrum.ear import check_install

    return check_install() == 0


@pytest.mark.slow
@pytest.mark.skipif(not (_kokoro_ready() and _ear_ready()), reason="kokoro or the ear missing")
def test_the_ear_hears_kokoro_say_a_name_right_and_a_wrong_reading_wrong() -> None:
    """The real loop's two halves agree: right IPA scores low, a wrong one high.

    kokoro takes IPA, so both readings are forced exactly: the target
    /fajnman/ and the French-letter misreading /fɛnman/. The ear must put the
    first under the threshold and the second clearly above it.
    """
    from speaker_helper.eardrum.ear import PhonemeEar
    from speaker_helper.eardrum.espeak import espeak_ipa
    from speaker_helper.eardrum.loop import DEFAULT_THRESHOLD
    from speaker_helper.eardrum.phones import word_distance
    from speaker_helper.lexicon import Lexicon, LexiconEntry
    from speaker_helper.speaker import Speaker

    ear = PhonemeEar()
    scores = {}
    for ipa in ("fajnman", "fɛnmɑ̃"):

        async def say(ipa: str = ipa) -> bytes:
            """Say the carrier with ``ipa`` spliced in for the name."""
            spk = Speaker(Settings.from_mapping({"backend": "kokoro", "language": "fr"}))
            trial = Lexicon([LexiconEntry("Feynman", "fr", ipa=ipa)])
            spk.lexicon = trial
            spk.engine._lexicon = trial  # type: ignore[attr-defined]
            try:
                return (
                    await spk.say("Je vous parle de Feynman aujourd'hui.", language="fr")
                ).wav_bytes
            finally:
                await spk.aclose()

        heard = [h.phone for h in ear.hear(asyncio.run(say()))]
        scores[ipa] = word_distance(
            heard,
            espeak_ipa("Je vous parle de", "fr"),
            ["fajnman"],
            espeak_ipa("aujourd'hui.", "fr"),
        ).score
    assert scores["fajnman"] <= DEFAULT_THRESHOLD < scores["fɛnmɑ̃"]
