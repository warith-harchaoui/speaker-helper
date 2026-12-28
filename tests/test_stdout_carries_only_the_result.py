"""
Standard output carries the result, and the journal goes to standard error.

``osh.init_logging()`` writes to stdout unless told otherwise, and the CLI
called it bare. Every INFO line then landed in the same stream as the
result, so ``speaker-helper health | jq`` or ``out=$(speaker-helper synth
…)`` read a journal line where they expected JSON or a path. ``synth`` was
worse off still: it reported the file it wrote only through that journal
line, so a script had nothing clean to read at all.

Author
------
Warith HARCHAOUI — https://linkedin.com/in/warith-harchaoui
"""

from __future__ import annotations

from pathlib import Path

from click.testing import CliRunner

from speaker_helper.cli import cli


def test_synth_prints_the_written_path_and_nothing_else(tmp_path: Path) -> None:
    """A script reading stdout gets the path; the progress line goes to stderr."""
    out = tmp_path / "bonjour.wav"
    result = CliRunner().invoke(cli, ["--backend", "mock", "synth", "Bonjour.", "-o", str(out)])
    assert result.exit_code == 0, result.output
    assert result.stdout.strip() == str(out)
    assert "wrote" in result.stderr


def test_a_refusal_is_reported_on_stderr() -> None:
    """An empty text is refused with exit 2, and the reason stays off stdout."""
    result = CliRunner().invoke(cli, ["--backend", "mock", "synth", "   "])
    assert result.exit_code == 2
    assert result.stdout == ""
    assert "no text provided" in result.stderr
