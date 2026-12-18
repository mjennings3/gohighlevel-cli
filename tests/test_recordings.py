"""Offline tests for conversations recording / transcription (HTTP mocked)."""
import json
from unittest import mock

from click.testing import CliRunner

from cli_anything.gohighlevel import gohighlevel_cli as cli
from cli_anything.gohighlevel.utils import ghl_client as api

WAV = b"RIFF\x24\x00\x00\x00WAVEfmt "


def _env(monkeypatch):
    monkeypatch.setenv("GHL_API_KEY", "pit-test")
    monkeypatch.setenv("GHL_LOCATION_ID", "LOC1")


def _resp(content=b"", ctype="audio/x-wav", js=None):
    r = mock.Mock()
    r.content = content
    r.headers = {"Content-Type": ctype}
    r.raise_for_status = lambda: None
    r.json = lambda: js
    return r


def test_recording_downloads_audio(monkeypatch, tmp_path):
    _env(monkeypatch)
    out = tmp_path / "call.wav"
    with mock.patch.object(api.requests, "get", return_value=_resp(WAV)) as g:
        res = CliRunner().invoke(cli.cli, ["conversations", "recording", "MSG1", "-o", str(out)])
    assert res.exit_code == 0, res.output
    assert out.read_bytes() == WAV
    args, kw = g.call_args
    assert args[0].endswith("/conversations/messages/MSG1/locations/LOC1/recording")
    assert kw["headers"]["Version"] == "v3"
    assert "python-requests" not in kw["headers"]["User-Agent"]


def test_recording_location_and_index(monkeypatch, tmp_path):
    _env(monkeypatch)
    out = tmp_path / "c.wav"
    with mock.patch.object(api.requests, "get", return_value=_resp(WAV)) as g:
        res = CliRunner().invoke(cli.cli, ["conversations", "recording", "M", "--location", "L9",
                                           "--index", "1", "-o", str(out)])
    assert res.exit_code == 0, res.output
    assert "/locations/L9/recording" in g.call_args[0][0]
    assert g.call_args[1]["params"] == {"index": 1}


def test_transcription(monkeypatch):
    _env(monkeypatch)
    with mock.patch.object(api.requests, "get", return_value=_resp(js={"transcript": "hi"})) as g:
        res = CliRunner().invoke(cli.cli, ["--json", "conversations", "transcription", "MSG1"])
    assert res.exit_code == 0, res.output
    assert json.loads(res.output) == {"transcript": "hi"}
    assert g.call_args[0][0].endswith("/conversations/locations/LOC1/messages/MSG1/transcription")
    assert g.call_args[1]["headers"]["Version"] == "v3"
