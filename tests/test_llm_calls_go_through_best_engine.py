"""Every LLM call of speaker-helper goes through ``best_engine_ai_helper.llm.chat``.

The four call sites used to take the model name from best-engine and send the
request with the ``ollama`` client. Since best-engine speaks to any
OpenAI-compatible server (llama-server, vLLM, Ollama), that client hit port
11434 whatever the configured server was, with a model it might not serve.
Here ``llm.chat`` is replaced by a fake: each site must reach it, with no
``ollama`` import left in the package.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

llm = pytest.importorskip("best_engine_ai_helper.llm")

PACKAGE = Path(__file__).resolve().parents[1] / "speaker_helper"


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """Replace ``llm.chat`` and record each call; the answer depends on the prompt."""
    seen: list[dict[str, Any]] = []

    def fake_chat(prompt: str, **kwargs: Any) -> str:
        seen.append({"prompt": prompt, **kwargs})
        if "chunk sizes" in prompt:
            return "[2, 1]"
        if '"arousal"' in prompt:
            return '{"arousal": "low", "valence": "negative", "emotion": "sad"}'
        return "èr-jé-pé-dé" if len(seen) == 1 else "fainemane"

    monkeypatch.setattr(llm, "chat", fake_chat)
    return seen


def test_no_module_imports_the_ollama_client() -> None:
    offenders = [
        str(p.relative_to(PACKAGE))
        for p in PACKAGE.rglob("*.py")
        if "import ollama" in p.read_text(encoding="utf-8")
    ]
    assert not offenders, offenders


def test_lexicon_respelling(calls: list[dict[str, Any]]) -> None:
    from speaker_helper.lexicon import _llm_respelling

    assert _llm_respelling("RGPD", "fr") == "èr-jé-pé-dé"
    assert calls and calls[0]["kind"] == "llm" and calls[0]["temperature"] == 0.0


def test_chunking_group_sizes(calls: list[dict[str, Any]]) -> None:
    from speaker_helper.chunking import _llm_group_sizes

    assert _llm_group_sizes(["Un.", "Deux.", "Trois."], "fr", 200) == [2, 1]
    assert len(calls) == 1


def test_eardrum_text_expression(calls: list[dict[str, Any]]) -> None:
    from speaker_helper.eardrum.expressive import infer_expression

    expression = infer_expression("Il nous a quittés ce matin.", "fr")
    assert expression is not None and expression.emotion == "sad"
    assert len(calls) == 1


def test_eardrum_proposal_folds_the_repeat_into_the_prompt(
    calls: list[dict[str, Any]],
) -> None:
    from speaker_helper.eardrum.loop import Attempt, propose_respelling
    from speaker_helper.eardrum.targets import Target

    history = [Attempt("èr-jé-pé-dé", "respelling", "llm", 0.5, [])]
    target = Target(variants=["fajnman"], language="fr", source="wiktionary")
    assert propose_respelling("Feynman", "fr", target, history) == "fainemane"
    # The first answer repeated an attempt: the second prompt says so.
    assert len(calls) == 2
    assert "already tried" in calls[1]["prompt"]
    assert calls[1]["temperature"] > calls[0]["temperature"]
