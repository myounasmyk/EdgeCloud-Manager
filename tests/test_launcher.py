"""Launcher helpers, friendly start files, and beginner dashboard markers."""

from __future__ import annotations

import socket
from pathlib import Path

from backend.config import _read_env_text
from scripts.start import (
    StartError,
    configured_ports,
    explain_busy_port,
    missing_python_message,
    port_in_use,
    python_ok,
    read_env_file,
    venv_python,
)

ROOT = Path(__file__).resolve().parent.parent


def test_python_version_gate():
    assert python_ok((3, 11))
    assert python_ok((3, 14))
    assert not python_ok((3, 10))
    assert not python_ok((3, 15))


def test_venv_python_paths_for_windows_and_unix():
    windows = venv_python(ROOT, "win32")
    unix = venv_python(ROOT, "linux")
    assert windows == ROOT / ".venv" / "Scripts" / "python.exe"
    assert unix == ROOT / ".venv" / "bin" / "python"


def test_port_in_use_detects_a_bound_socket():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        sock.listen(1)
        port = sock.getsockname()[1]
        assert port_in_use(port) is True
    assert port_in_use(port) is False


def test_env_file_accepts_windows_bom_and_utf16(tmp_path):
    utf8_bom = tmp_path / "utf8.env"
    utf8_bom.write_bytes(b"\xef\xbb\xbfEDGE_PORT=8000\nCLOUD_PORT=8001\n")
    assert read_env_file(utf8_bom)["EDGE_PORT"] == "8000"

    utf16 = tmp_path / "utf16.env"
    utf16.write_text("EDGE_PORT=8100\nCLOUD_PORT=8101\n", encoding="utf-16")
    values = read_env_file(utf16)
    assert values["EDGE_PORT"] == "8100"
    assert values["CLOUD_PORT"] == "8101"
    assert "8100" in _read_env_text(utf16)


def test_configured_ports_read_dotenv(tmp_path, monkeypatch):
    env_path = tmp_path / ".env"
    env_path.write_text("EDGE_PORT=9000\nCLOUD_PORT=9001\n", encoding="utf-8")
    monkeypatch.setattr("scripts.start.ROOT", tmp_path)
    assert configured_ports(tmp_path) == (9000, 9001)


def test_friendly_start_errors():
    missing = missing_python_message()
    busy = explain_busy_port(8000, "local device (Edge)")
    assert isinstance(missing, StartError)
    assert "Python 3.11" in missing.title
    assert "PATH" in missing.detail
    assert "8000" in busy.title
    assert "already in use" in busy.title
    assert "Close" in busy.detail


def test_start_files_exist_and_call_the_python_launcher():
    bat = (ROOT / "start.bat").read_text(encoding="utf-8")
    shell = (ROOT / "start.sh").read_text(encoding="utf-8")
    command = (ROOT / "start.command").read_text(encoding="utf-8")
    assert "scripts\\start.py" in bat or "scripts/start.py" in bat
    assert "Python 3.11" in bat
    assert "scripts/start.py" in shell
    assert "start.sh" in command
    assert (ROOT / "scripts" / "start.py").exists()


def test_farmer_and_operator_pages_exist():
    farmer = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    operator = (ROOT / "frontend" / "operator.html").read_text(encoding="utf-8")
    guide = (ROOT / "frontend" / "js" / "guide.js").read_text(encoding="utf-8")
    farmer_js = (ROOT / "frontend" / "js" / "farmer.js").read_text(encoding="utf-8")
    assert "Open the demo farm" in farmer
    assert "اردو" in farmer
    assert "Do I need to water?" in farmer_js
    assert "کیا پانی دینا ہے؟" in farmer_js
    assert "Operator sign in" in operator
    assert "Start guided demo" in operator
    assert "actually happened" in guide
    assert (ROOT / "frontend" / "manifest.json").exists()
