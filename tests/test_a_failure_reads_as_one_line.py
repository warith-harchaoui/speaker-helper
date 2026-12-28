"""
A failure the world causes reads as one line, and a bug keeps its traceback.

``speaker-helper --backend nope synth hi`` printed the router's whole stack to
say that no backend is called ``nope``. Failures that come from a file, the
network, a missing extra or the input now print one line on stderr
(``Error: <type>: <message>``) and exit 1. Ctrl-C exits 130, the shell
convention. Any other exception is a bug in this package and still surfaces
whole, so that it gets reported.

Author
------
Warith HARCHAOUI — https://linkedin.com/in/warith-harchaoui
"""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner

import speaker_helper.cli as cli_module
from speaker_helper.cli import cli


def _synth(tmp_path: Path, backend: str = "mock") -> list[str]:
    return ["--backend", backend, "synth", "Bonjour.", "-o", str(tmp_path / "a.wav")]


def test_an_unknown_backend_is_one_line_on_stderr(tmp_path: Path) -> None:
    result = CliRunner().invoke(cli, _synth(tmp_path, "nope"))
    assert result.exit_code == 1
    assert "Traceback" not in result.output
    assert result.stdout == ""
    assert result.stderr.startswith("Error: ValueError: unknown backend 'nope'")


def test_ctrl_c_exits_130(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def interrupted(*_args, **_kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(cli_module, "Speaker", interrupted)
    assert CliRunner().invoke(cli, _synth(tmp_path)).exit_code == 130


def test_a_bug_keeps_its_traceback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(*_args, **_kwargs):
        raise TypeError("a bug in this package")

    monkeypatch.setattr(cli_module, "Speaker", broken)
    result = CliRunner().invoke(cli, _synth(tmp_path))
    assert isinstance(result.exception, TypeError)
