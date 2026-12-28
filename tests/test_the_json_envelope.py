"""
Every JSON the CLI prints is one envelope, ``{ok, data, error}``.

The suite settled the contract on 2026-12-28 (see
:mod:`speaker_helper.envelope`). Two things changed here for it. ``route``
and ``eval`` took ``--json PATH`` to write a file, while every other brick
reads ``--json`` as "print JSON": the file option is now ``--json-out``, and
``--json`` prints the envelope. ``health``, JSON by default, is wrapped too.

Author
------
Warith HARCHAOUI — https://linkedin.com/in/warith-harchaoui
"""

from __future__ import annotations

import json
from pathlib import Path

from click.testing import CliRunner

from speaker_helper.cli import cli


def _envelope(stdout: str) -> dict:
    payload = json.loads(stdout)
    assert set(payload) == {"ok", "data", "error"}
    return payload


def test_health_is_wrapped() -> None:
    result = CliRunner().invoke(cli, ["--backend", "mock", "health"])
    assert result.exit_code == 0, result.output
    payload = _envelope(result.stdout)
    assert payload["ok"] is True
    assert payload["data"]["status"] == "ok"


def test_route_prints_the_envelope_with_json() -> None:
    result = CliRunner().invoke(cli, ["route", "--condition", "offline", "--json"])
    assert result.exit_code == 0, result.output
    payload = _envelope(result.stdout)
    assert payload["ok"] is True
    assert payload["error"] is None
    assert payload["data"]["condition"] == "offline"


def test_route_writes_the_file_with_json_out(tmp_path: Path) -> None:
    out = tmp_path / "decision.json"
    result = CliRunner().invoke(cli, ["route", "--condition", "offline", "--json-out", str(out)])
    assert result.exit_code == 0, result.output
    # The file holds the decision itself; stdout keeps the human summary.
    assert json.loads(out.read_text(encoding="utf-8"))["condition"] == "offline"
    assert "condition=offline" in result.stdout


def test_an_infeasible_route_is_a_failed_envelope() -> None:
    result = CliRunner().invoke(
        cli, ["route", "--condition", "offline", "--quality-floor", "0.999", "--json"]
    )
    assert result.exit_code == 2
    payload = _envelope(result.stdout)
    assert payload["ok"] is False
    assert payload["data"] is None
    assert payload["error"]["type"] == "UsageError"


def test_a_failure_in_json_mode_is_a_failed_envelope() -> None:
    result = CliRunner().invoke(cli, ["--backend", "nope", "health"])
    assert result.exit_code == 1
    payload = _envelope(result.stdout)
    assert payload["error"]["type"] == "ValueError"
    assert "unknown backend 'nope'" in payload["error"]["message"]
    # The one line of the error contract still reaches stderr.
    assert result.stderr.startswith("Error: ValueError: ")


def test_voices_lists_dicts_with_json() -> None:
    result = CliRunner().invoke(cli, ["--backend", "mock", "voices", "--json"])
    assert result.exit_code == 0, result.output
    voices = _envelope(result.stdout)["data"]
    assert voices
    assert {"voice_id", "language"} <= set(voices[0])
