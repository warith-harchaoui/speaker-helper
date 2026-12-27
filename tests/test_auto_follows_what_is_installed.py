"""``backend=auto`` never lands on an engine this machine lacks.

The DX review of 2026-12-26 installed ``[kokoro]`` as the README says, then
ran ``health`` and ``synth``: the router had chosen chatterbox (the owner's
ratified choice for French), which was not installed, so both failed and
suggested installing torch.
"""

from __future__ import annotations

import pytest

from speaker_helper import engine
from speaker_helper.config import Settings


def _auto() -> Settings:
    return Settings.from_mapping({"backend": "auto", "language": "fr", "mode": "offline"})


def test_a_missing_routed_engine_falls_back_to_kokoro(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(engine, "_installed", lambda backend: backend == "kokoro")
    assert engine.resolve_auto(_auto()).backend == "kokoro"


def test_the_owners_choice_wins_when_its_engine_is_installed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(engine, "_installed", lambda backend: True)
    assert engine.resolve_auto(_auto()).backend == "chatterbox"


def test_engine_alone_picks_the_backend_it_names() -> None:
    """``speaker-helper --engine kokoro voices`` listed another engine's voice:
    --engine was a label, and the backend stayed ``auto``."""
    from types import SimpleNamespace

    from speaker_helper.cli import _settings_from_args

    def args(**kw):
        base = {"config": None, "backend": None, "engine": None, "command": "voices"}
        return SimpleNamespace(**{**base, **kw})

    assert _settings_from_args(args(engine="kokoro")).backend == "kokoro"
    assert _settings_from_args(args(engine="kokoro", backend="mock")).backend == "mock"
    assert _settings_from_args(args(engine="some-model-id")).backend == Settings().backend


def test_a_missing_chatterbox_says_install_not_upgrade(monkeypatch: pytest.MonkeyPatch) -> None:
    """With nothing installed, the message said "has no 'multilingual' model; upgrade it"."""
    from speaker_helper.backends import chatterbox

    def nothing(name: str, *_a: object):
        raise ImportError(name)

    monkeypatch.setattr(chatterbox.importlib, "import_module", nothing)
    bare = object.__new__(chatterbox.ChatterboxEngine)
    with pytest.raises(RuntimeError, match="is not installed") as info:
        bare._load("multilingual")
    assert "upgrade" not in str(info.value)
