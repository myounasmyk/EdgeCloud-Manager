"""One-click local start for EdgeCloud Manager.

This script is meant to be launched by start.bat (Windows) or start.sh
(macOS/Linux). It uses only the Python standard library until the project
virtual environment is ready, then it starts both services and opens the
dashboard.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIN_PYTHON = (3, 11)
# onnxruntime currently publishes wheels for CPython 3.11 through 3.14 only.
MAX_PYTHON = (3, 14)
DEFAULT_EDGE_PORT = 8000
DEFAULT_CLOUD_PORT = 8001
VENV_DIR = ROOT / ".venv"
REQUIREMENTS = ROOT / "requirements.txt"
STAMP_NAME = ".edgecloud-requirements"
SETUP_TIMEOUT_SEC = 600
HEALTH_TIMEOUT_SEC = 40.0

# Keep a reference so the Windows console handler is not garbage-collected.
_WIN_HANDLER = None
_CHILDREN: list[subprocess.Popen] = []


class StartError(Exception):
    """A problem the operator can fix, written in plain English."""

    def __init__(self, title: str, detail: str) -> None:
        super().__init__(title)
        self.title = title
        self.detail = detail


def say(message: str = "") -> None:
    print(message, flush=True)


def banner() -> None:
    say()
    say("EdgeCloud Manager")
    say("Starting the farm dashboard on this computer.")
    say()


def python_ok(version: tuple[int, int] | None = None) -> bool:
    current = version or sys.version_info[:2]
    return MIN_PYTHON <= current <= MAX_PYTHON


def venv_python(root: Path | None = None, platform: str | None = None) -> Path:
    base = root or ROOT
    system = platform or sys.platform
    if system == "win32":
        return base / ".venv" / "Scripts" / "python.exe"
    return base / ".venv" / "bin" / "python"


def venv_pip(root: Path | None = None, platform: str | None = None) -> Path:
    python = venv_python(root, platform)
    if (platform or sys.platform) == "win32":
        return python.with_name("pip.exe")
    return python.with_name("pip")


def requirements_stamp(root: Path | None = None) -> Path:
    return (root or ROOT) / ".venv" / STAMP_NAME


def read_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    raw = path.read_bytes()
    text = None
    for encoding in ("utf-8-sig", "utf-8", "utf-16"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = raw.decode("utf-8", errors="replace")
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def configured_ports(root: Path | None = None) -> tuple[int, int]:
    env = read_env_file((root or ROOT) / ".env")
    edge = int(env.get("EDGE_PORT") or os.getenv("EDGE_PORT") or DEFAULT_EDGE_PORT)
    cloud = int(env.get("CLOUD_PORT") or os.getenv("CLOUD_PORT") or DEFAULT_CLOUD_PORT)
    return edge, cloud


def port_in_use(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.4)
        return sock.connect_ex((host, port)) == 0


def health_ok(url: str, timeout: float = 1.5) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            if response.status >= 500:
                return False
            payload = json.loads(response.read().decode("utf-8"))
            return payload.get("status") == "ok"
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError, ValueError):
        return False


def internet_available(host: str = "pypi.org", port: int = 443, timeout: float = 5.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def packages_ready(python: Path) -> bool:
    probe = (
        "import fastapi, uvicorn, sklearn, pandas, numpy, joblib, "
        "psutil, PIL, httpx, onnxruntime, matplotlib"
    )
    try:
        subprocess.check_call(
            [str(python), "-c", probe],
            cwd=ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except (subprocess.CalledProcessError, OSError):
        return False


def stamp_matches(root: Path | None = None) -> bool:
    stamp = requirements_stamp(root)
    req = (root or ROOT) / "requirements.txt"
    if not stamp.exists() or not req.exists():
        return False
    try:
        return stamp.read_text(encoding="utf-8") == req.read_text(encoding="utf-8")
    except OSError:
        return False


def write_stamp(root: Path | None = None) -> None:
    stamp = requirements_stamp(root)
    req = (root or ROOT) / "requirements.txt"
    stamp.write_text(req.read_text(encoding="utf-8"), encoding="utf-8")


def find_system_python() -> str:
    if python_ok() and Path(sys.executable).exists():
        return sys.executable
    candidates = []
    if sys.platform == "win32":
        candidates.extend(["py -3.12", "py -3.14", "py -3.13", "py -3.11", "python", "python3"])
    else:
        candidates.extend(["python3", "python"])
    for name in candidates:
        parts = name.split()
        executable = shutil.which(parts[0])
        if not executable:
            continue
        try:
            output = subprocess.check_output(
                [*parts, "-c", "import sys; print('%d.%d' % sys.version_info[:2])"],
                text=True,
                stderr=subprocess.DEVNULL,
            ).strip()
            major, minor = (int(part) for part in output.split(".", 1))
        except (subprocess.CalledProcessError, ValueError, OSError):
            continue
        if python_ok((major, minor)):
            return executable if len(parts) == 1 else name
    raise missing_python_message()


def missing_python_message() -> StartError:
    return StartError(
        "Python 3.11, 3.12, 3.13 or 3.14 was not found.",
        "Install Python 3.12 or 3.14 from https://www.python.org/downloads/ and tick "
        '"Add python.exe to PATH" on Windows. Python 3.15 is too new for one required package. '
        "Then double-click the start file again.",
    )


def ensure_venv(python: str) -> Path:
    target = venv_python()
    if target.exists():
        try:
            output = subprocess.check_output(
                [str(target), "-c", "import sys; print('%d.%d' % sys.version_info[:2])"],
                text=True,
                stderr=subprocess.DEVNULL,
            ).strip()
            major, minor = (int(part) for part in output.split(".", 1))
        except (subprocess.CalledProcessError, ValueError, OSError):
            major, minor = (0, 0)
        if python_ok((major, minor)):
            return target
        say("The private Python environment uses a Python version this app cannot install.")
        say("Creating it again with a supported Python.")
        shutil.rmtree(VENV_DIR, ignore_errors=True)
    say("First start: creating a private Python environment in the .venv folder.")
    say("This only happens once.")
    try:
        subprocess.check_call([python, "-m", "venv", str(VENV_DIR)], cwd=ROOT)
    except subprocess.CalledProcessError as exc:
        raise StartError(
            "Could not create the private Python environment.",
            "Reinstall Python 3.11 or newer and include the venv / pip options. "
            f"Details: {exc}",
        ) from exc
    if not target.exists():
        raise StartError(
            "The private Python environment was not created.",
            "Check that this folder is writable, then try again.",
        )
    return target


def install_requirements(python: Path) -> None:
    if packages_ready(python) and stamp_matches():
        say("Required packages are already installed.")
        return
    say("First start: downloading and installing the required packages.")
    say("This needs the internet and can take a few minutes.")
    if not internet_available():
        raise StartError(
            "This computer could not reach the internet.",
            "The first start has to download Python packages. Connect to the internet, "
            "then start EdgeCloud Manager again. Later starts work offline.",
        )
    commands = [
        [str(python), "-m", "pip", "install", "--upgrade", "pip"],
        [str(python), "-m", "pip", "install", "-r", str(REQUIREMENTS)],
    ]
    for command in commands:
        try:
            subprocess.check_call(command, cwd=ROOT, timeout=SETUP_TIMEOUT_SEC)
        except subprocess.TimeoutExpired as exc:
            raise StartError(
                "Package install took too long.",
                "Check the internet connection and try again.",
            ) from exc
        except subprocess.CalledProcessError as exc:
            if not internet_available():
                raise StartError(
                    "This computer could not reach the internet.",
                    "The first start has to download Python packages. Connect to the internet, "
                    "then start EdgeCloud Manager again.",
                ) from exc
            raise StartError(
                "Could not install the required packages.",
                "Read the messages above. If the download failed, check the internet "
                "connection and try again.",
            ) from exc
    if not packages_ready(python):
        raise StartError(
            "The packages installed, but a required library is still missing.",
            "Delete the .venv folder and start again so setup can run from scratch.",
        )
    write_stamp()
    say("Packages are ready.")


def ensure_local_env() -> None:
    env_path = ROOT / ".env"
    if env_path.exists():
        say("Using the existing settings file (.env).")
        return
    say("First start: creating a private settings file (.env).")
    helper = ROOT / "scripts" / "ensure_env.py"
    python = venv_python()
    subprocess.check_call([str(python), str(helper)], cwd=ROOT)


def already_running(edge_port: int, cloud_port: int) -> bool:
    return health_ok(f"http://127.0.0.1:{edge_port}/health") and health_ok(
        f"http://127.0.0.1:{cloud_port}/health"
    )


def explain_busy_port(port: int, role: str) -> StartError:
    return StartError(
        f"Port {port} is already in use, so the {role} could not start.",
        "Close the other program that is using that port, or close a previous "
        "EdgeCloud Manager window, then try again.",
    )


def wait_for_health(url: str, proc: subprocess.Popen | None, label: str, timeout: float = HEALTH_TIMEOUT_SEC) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc is not None and proc.poll() is not None:
            raise StartError(
                f"The {label} stopped while starting.",
                "Read the messages above. If a port is busy, close the other program and try again.",
            )
        if health_ok(url):
            return
        time.sleep(0.3)
    raise StartError(
        f"The {label} did not become ready in time.",
        "Wait a few seconds and start again. If this keeps happening, restart the computer.",
    )


def popen_kwargs() -> dict:
    kwargs: dict = {"cwd": str(ROOT)}
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP  # type: ignore[attr-defined]
    return kwargs


def service_env(role: str) -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    if role == "edge":
        env["OMP_NUM_THREADS"] = "1"
        env["OPENBLAS_NUM_THREADS"] = "1"
        env["MKL_NUM_THREADS"] = "1"
        env["NUMEXPR_NUM_THREADS"] = "1"
    return env


def start_service(python: Path, module: str, role: str) -> subprocess.Popen:
    proc = subprocess.Popen(
        [str(python), "-m", module],
        env=service_env(role),
        **popen_kwargs(),
    )
    _CHILDREN.append(proc)
    return proc


def stop_process(proc: subprocess.Popen | None) -> None:
    if proc is None or proc.poll() is not None:
        return
    try:
        if sys.platform == "win32":
            proc.terminate()
        else:
            proc.send_signal(signal.SIGTERM)
        proc.wait(timeout=6)
    except subprocess.TimeoutExpired:
        proc.kill()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            pass
    except OSError:
        try:
            proc.kill()
        except OSError:
            pass


def stop_all() -> None:
    for proc in list(_CHILDREN):
        stop_process(proc)
    _CHILDREN.clear()


def install_windows_close_handler() -> None:
    global _WIN_HANDLER
    if sys.platform != "win32":
        return
    import ctypes

    handler_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_uint)

    def _handler(ctrl_type: int) -> bool:
        # 0=Ctrl+C, 1=Ctrl+Break, 2=close window, 5=logoff, 6=shutdown
        if ctrl_type in {0, 1, 2, 5, 6}:
            stop_all()
            return False
        return False

    _WIN_HANDLER = handler_type(_handler)
    ctypes.windll.kernel32.SetConsoleCtrlHandler(_WIN_HANDLER, True)


def open_dashboard(url: str) -> None:
    say(f"Opening the dashboard: {url}")
    try:
        webbrowser.open(url, new=2)
    except Exception:
        say("Could not open the browser automatically.")
        say(f"Open this address yourself: {url}")


def reexec_in_venv(python: Path) -> None:
    current = Path(sys.executable).resolve()
    target = python.resolve()
    if current == target:
        return
    say("Continuing with the project's private Python.")
    completed = subprocess.call([str(python), str(Path(__file__).resolve()), *sys.argv[1:]], cwd=ROOT)
    raise SystemExit(completed)


def run_checks() -> tuple[int, int]:
    if not python_ok():
        raise missing_python_message()
    edge_port, cloud_port = configured_ports()
    return edge_port, cloud_port


def setup(python_for_venv: str | None = None) -> Path:
    if not python_ok() and python_for_venv is None:
        python_for_venv = find_system_python()
    creator = python_for_venv or sys.executable
    python = ensure_venv(creator)
    reexec_in_venv(python)
    install_requirements(python)
    ensure_local_env()
    return python


def start_services(python: Path, edge_port: int, cloud_port: int, open_browser: bool) -> None:
    dashboard = f"http://127.0.0.1:{edge_port}"
    if already_running(edge_port, cloud_port):
        say("EdgeCloud Manager is already running on this computer.")
        if open_browser:
            open_dashboard(dashboard)
        say("You can close this window. The other window is still serving the dashboard.")
        return

    if port_in_use(cloud_port) and not health_ok(f"http://127.0.0.1:{cloud_port}/health"):
        raise explain_busy_port(cloud_port, "remote server (Cloud)")
    if port_in_use(edge_port) and not health_ok(f"http://127.0.0.1:{edge_port}/health"):
        raise explain_busy_port(edge_port, "local device (Edge)")

    say("Starting the remote server (Cloud)...")
    cloud = None
    edge = None
    if not health_ok(f"http://127.0.0.1:{cloud_port}/health"):
        cloud = start_service(python, "backend.cloud_app", "cloud")
        wait_for_health(f"http://127.0.0.1:{cloud_port}/health", cloud, "remote server (Cloud)")
    say("Remote server is ready.")

    say("Starting the local device (Edge) and dashboard...")
    if not health_ok(f"http://127.0.0.1:{edge_port}/health"):
        edge = start_service(python, "backend.edge_app", "edge")
        wait_for_health(f"http://127.0.0.1:{edge_port}/health", edge, "local device (Edge)")
    say("Dashboard is ready.")
    say()
    say(f"Dashboard: {dashboard}")
    say("Open the farmer app and use Open demo farm, or sign in.")
    say("Operator dashboard: http://127.0.0.1:%s/operator" % edge_port)
    say("Leave this window open while you use the dashboard.")
    say("To stop both services, press Ctrl+C or close this window.")
    say()
    if open_browser:
        open_dashboard(dashboard)

    try:
        while True:
            if cloud is not None and cloud.poll() is not None:
                raise StartError(
                    "The remote server (Cloud) stopped unexpectedly.",
                    "Start EdgeCloud Manager again. If a port is busy, close the other program first.",
                )
            if edge is not None and edge.poll() is not None:
                raise StartError(
                    "The local device (Edge) stopped unexpectedly.",
                    "Start EdgeCloud Manager again. If a port is busy, close the other program first.",
                )
            time.sleep(0.4)
    except KeyboardInterrupt:
        say()
        say("Stopping both services...")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Start EdgeCloud Manager with one click")
    parser.add_argument("--no-browser", action="store_true", help="Do not open the dashboard in a browser")
    parser.add_argument("--setup-only", action="store_true", help="Install packages and create .env, then exit")
    parser.add_argument("--check", action="store_true", help="Check Python, ports and setup without starting services")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    banner()
    install_windows_close_handler()
    try:
        if not python_ok():
            if sys.version_info[:2] > MAX_PYTHON:
                say(missing_python_message().title)
                say(missing_python_message().detail)
            found = find_system_python()
            if found and Path(found).exists() and Path(found).resolve() != Path(sys.executable).resolve():
                completed = subprocess.call([found, str(Path(__file__).resolve()), *sys.argv[1:]], cwd=ROOT)
                return completed
            raise missing_python_message()
        python = setup()
        edge_port, cloud_port = configured_ports()
        if args.check:
            say(f"Python: {sys.version.split()[0]}")
            say(f"Dashboard port: {edge_port}")
            say(f"Cloud port: {cloud_port}")
            if already_running(edge_port, cloud_port):
                say("Both services are already running.")
            elif port_in_use(edge_port) or port_in_use(cloud_port):
                raise explain_busy_port(
                    edge_port if port_in_use(edge_port) else cloud_port,
                    "local device (Edge)" if port_in_use(edge_port) else "remote server (Cloud)",
                )
            else:
                say("Ports are free. Setup looks ready.")
            return 0
        if args.setup_only:
            say("Setup finished. You can start the dashboard with the start file.")
            return 0
        start_services(python, edge_port, cloud_port, open_browser=not args.no_browser)
        return 0
    except StartError as exc:
        say()
        say(exc.title)
        say(exc.detail)
        say()
        return 1
    except KeyboardInterrupt:
        say()
        say("Stopping both services...")
        return 0
    finally:
        stop_all()


if __name__ == "__main__":
    raise SystemExit(main())
