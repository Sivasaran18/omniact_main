"""OMNIACT — macOS Background LaunchAgent Manager.

Integrates OMNIACT with macOS launchd architecture, enabling persistent background execution
of the FastAPI backend and autonomous scheduler without requiring an open Terminal window.

Usage:
    python macos_service.py install    # Register and start the background LaunchAgent
    python macos_service.py status     # Check background daemon health and launchctl status
    python macos_service.py logs       # View recent daemon logs
    python macos_service.py uninstall  # Safely stop and unregister the LaunchAgent
"""
from __future__ import annotations

import os
import plistlib
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
VENV_PYTHON = PROJECT_DIR / ".venv" / "bin" / "python"
LAUNCH_AGENTS_DIR = Path.home() / "Library" / "LaunchAgents"
SERVICE_LABEL = "com.omniact.backend"
PLIST_PATH = LAUNCH_AGENTS_DIR / f"{SERVICE_LABEL}.plist"
LOGS_DIR = PROJECT_DIR / ".taskpilot_private" / "logs"


def get_uid() -> int:
    return os.getuid()


def generate_plist_dict() -> dict:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    return {
        "Label": SERVICE_LABEL,
        "ProgramArguments": [
            str(VENV_PYTHON),
            "-m",
            "uvicorn",
            "api:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
            "--log-level",
            "info",
        ],
        "WorkingDirectory": str(PROJECT_DIR),
        "RunAtLoad": True,
        "KeepAlive": True,
        "StandardOutPath": str(LOGS_DIR / "backend.out.log"),
        "StandardErrorPath": str(LOGS_DIR / "backend.err.log"),
        "EnvironmentVariables": {
            "PYTHONUNBUFFERED": "1",
            "PATH": f"{PROJECT_DIR / '.venv' / 'bin'}:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
            "OMNIACT_TIMEZONE": "Asia/Kolkata",
        },
    }


def run_cmd(*args) -> subprocess.CompletedProcess:
    return subprocess.run(args, text=True, capture_output=True)


def install():
    if not VENV_PYTHON.is_file():
        sys.exit("Error: .venv/bin/python not found. Please setup the Python virtual environment first.")

    LAUNCH_AGENTS_DIR.mkdir(parents=True, exist_ok=True)
    uid = get_uid()

    # If already running, unload first
    if PLIST_PATH.is_file():
        run_cmd("launchctl", "bootout", f"gui/{uid}", str(PLIST_PATH))

    # Write plist
    plist_data = plistlib.dumps(generate_plist_dict())
    PLIST_PATH.write_bytes(plist_data)

    # Bootstrap LaunchAgent
    res = run_cmd("launchctl", "bootstrap", f"gui/{uid}", str(PLIST_PATH))
    if res.returncode != 0:
        print(f"⚠️ launchctl bootstrap returned non-zero ({res.stderr.strip()})")
        print("Attempting launchctl load fallback...")
        run_cmd("launchctl", "load", "-w", str(PLIST_PATH))

    print("=================================================================")
    print("  ✦ OMNIACT BACKGROUND SERVICE INSTALLED (macOS launchd)")
    print("=================================================================")
    print(f"  • Service Label : {SERVICE_LABEL}")
    print(f"  • Plist Target  : {PLIST_PATH}")
    print(f"  • Logs Directory: {LOGS_DIR}")
    print(f"  • API Address   : http://127.0.0.1:8000")
    print("=================================================================")
    print("  ✅ The OMNIACT daemon is now running in the background.")
    print("  No Terminal window needs to remain open.")
    print("")
    print("  ⚠️ IMPORTANT OPERATIONAL NOTICE:")
    print("  Background tasks and automations require your Mac to remain")
    print("  powered on and logged in with Ollama accessible. Local jobs")
    print("  cannot execute while the Mac is powered off or in deep sleep.")
    print("=================================================================")


def status():
    uid = get_uid()
    res = run_cmd("launchctl", "print", f"gui/{uid}/{SERVICE_LABEL}")
    is_loaded = (res.returncode == 0)

    print("=================================================================")
    print("  ✦ OMNIACT BACKGROUND SERVICE STATUS")
    print("=================================================================")
    print(f"  • Service Label   : {SERVICE_LABEL}")
    print(f"  • launchd State   : {'LOADED & ACTIVE' if is_loaded else 'NOT LOADED'}")
    print(f"  • Plist Location  : {PLIST_PATH} ({'Exists' if PLIST_PATH.is_file() else 'Missing'})")

    # Check API health
    import urllib.request
    try:
        req = urllib.request.Request("http://127.0.0.1:8000/api/status")
        with urllib.request.urlopen(req, timeout=1.5) as response:
            if response.status == 200:
                print("  • API Health Check: 🟢 ONLINE (http://127.0.0.1:8000/api/status)")
    except Exception:
        print("  • API Health Check: 🔴 UNREACHABLE")

    print(f"  • Stdout Log      : {LOGS_DIR / 'backend.out.log'}")
    print(f"  • Stderr Log      : {LOGS_DIR / 'backend.err.log'}")
    print("=================================================================")


def uninstall():
    uid = get_uid()
    if PLIST_PATH.is_file():
        run_cmd("launchctl", "bootout", f"gui/{uid}", str(PLIST_PATH))
        try:
            PLIST_PATH.unlink()
        except Exception:
            pass
        print(f"✓ Stopped and removed {SERVICE_LABEL}")
    else:
        print(f"Service {SERVICE_LABEL} was not installed.")
    print("OMNIACT SQLite databases, files, and workspace remain completely intact.")


def logs():
    out_file = LOGS_DIR / "backend.out.log"
    err_file = LOGS_DIR / "backend.err.log"
    print("=== Last 25 lines of backend.out.log ===")
    if out_file.is_file():
        lines = out_file.read_text(encoding="utf-8", errors="ignore").splitlines()
        for line in lines[-25:]:
            print(line)
    else:
        print("(No stdout log found)")

    print("\n=== Last 25 lines of backend.err.log ===")
    if err_file.is_file():
        lines = err_file.read_text(encoding="utf-8", errors="ignore").splitlines()
        for line in lines[-25:]:
            print(line)
    else:
        print("(No stderr log found)")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("install", "status", "uninstall", "logs"):
        print("Usage: python macos_service.py [install | status | uninstall | logs]")
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd == "install":
        install()
    elif cmd == "status":
        status()
    elif cmd == "uninstall":
        uninstall()
    elif cmd == "logs":
        logs()

