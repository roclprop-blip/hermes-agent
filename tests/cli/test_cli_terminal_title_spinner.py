"""Tests for the CLI terminal-tab title spinner."""

import sys
import time
from unittest.mock import patch

from cli import HermesCLI


class _FakeStdout:
    def __init__(self):
        self.chunks = []
        self.flush_count = 0

    def write(self, text):
        self.chunks.append(text)

    def flush(self):
        self.flush_count += 1

    def isatty(self):
        return True


class _NonTtyStdout(_FakeStdout):
    def isatty(self):
        return False


class _FakePromptOutput:
    def __init__(self):
        self.chunks = []
        self.flush_count = 0

    def write_raw(self, text):
        self.chunks.append(("raw", text))

    def write(self, text):
        self.chunks.append(("write", text))

    def flush(self):
        self.flush_count += 1


class _FakeApp:
    def __init__(self, output):
        self.output = output


def _make_cli(enabled=True):
    cli_obj = HermesCLI.__new__(HermesCLI)
    cli_obj.tab_title_spinner = enabled
    cli_obj._tab_title_label = "profile-maintainer"
    cli_obj._tab_title_spinner_thread = None
    cli_obj._tab_title_spinner_stop = None
    cli_obj._tab_title_spinner_interval = 0.01
    cli_obj._spinner_text = ""
    return cli_obj


def test_terminal_title_spinner_emits_osc_titles_and_stops_cleanly():
    cli_obj = _make_cli(enabled=True)
    fake_stdout = _FakeStdout()

    with patch.object(sys, "stdout", fake_stdout):
        cli_obj._start_tab_title_spinner()
        time.sleep(0.035)
        cli_obj._stop_tab_title_spinner()

    output = "".join(fake_stdout.chunks)
    assert "\033]0;" in output
    assert "profile-maintainer ·" in output
    assert "Hermes" not in output
    assert "thinking" not in output
    assert "idle" not in output
    assert "\033]0;profile-maintainer · ✓\a" in output
    assert cli_obj._tab_title_spinner_thread is None
    assert fake_stdout.flush_count >= 2


def test_terminal_title_spinner_uses_current_spinner_text_and_sanitizes_title():
    cli_obj = _make_cli(enabled=True)
    fake_stdout = _FakeStdout()
    cli_obj._spinner_text = "running \033bad\a title"

    with patch.object(sys, "stdout", fake_stdout):
        cli_obj._write_terminal_title(cli_obj._build_tab_title("⠋"))

    output = "".join(fake_stdout.chunks)
    assert output == "\033]0;profile-maintainer · ⠋\a"


def test_terminal_title_spinner_does_not_write_when_disabled_or_not_tty():
    disabled_cli = _make_cli(enabled=False)
    fake_stdout = _FakeStdout()
    with patch.object(sys, "stdout", fake_stdout):
        disabled_cli._start_tab_title_spinner()
    assert fake_stdout.chunks == []

    non_tty_cli = _make_cli(enabled=True)
    non_tty = _NonTtyStdout()
    with patch.object(sys, "stdout", non_tty):
        non_tty_cli._start_tab_title_spinner()
    assert non_tty.chunks == []


def test_terminal_title_spinner_writes_through_prompt_toolkit_output_when_stdout_is_proxy():
    cli_obj = _make_cli(enabled=True)
    prompt_output = _FakePromptOutput()
    cli_obj._app = _FakeApp(prompt_output)
    non_tty = _NonTtyStdout()
    cli_obj._spinner_text = "prompt output"

    with patch.object(sys, "stdout", non_tty):
        cli_obj._write_terminal_title(cli_obj._build_tab_title("⠋"))

    assert prompt_output.chunks == [("raw", "\033]0;profile-maintainer · ⠋\a")]
    assert prompt_output.flush_count == 1
    assert non_tty.chunks == []


def test_terminal_title_label_uses_profile_name_from_hermes_home(monkeypatch):
    cli_obj = _make_cli(enabled=True)
    monkeypatch.setenv("HERMES_HOME", "/tmp/.hermes/profiles/backtester")

    assert cli_obj._default_tab_title_label() == "backtester"
