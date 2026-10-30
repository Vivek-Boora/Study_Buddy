#!/usr/bin/env python3
"""Start the Study Buddy backend (FastAPI) and frontend (React + Vite) together.

    python start_services.py
"""
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
API = "http://127.0.0.1:8000"


def wait_for_backend(timeout: int = 180) -> bool:
    # First start downloads the embedding model, so allow a generous timeout.
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{API}/health", timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(1)
    return False


def main():
    print("Study Buddy — starting services")
    backend = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.api_chroma:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=ROOT,
    )
    print("… waiting for the backend at", API)
    if not wait_for_backend():
        print("Backend did not start. Check the log above.")
        backend.terminate()
        return

    npm = shutil.which("npm")
    if not npm:
        print("npm was not found. Install Node.js 18+ from https://nodejs.org and run again.")
        backend.terminate()
        return
    web = ROOT / "frontend"
    if not (web / "node_modules").exists():
        print("… installing frontend packages (first run only)")
        subprocess.run([npm, "install", "--no-audit", "--no-fund"], cwd=web, check=True)
    frontend = subprocess.Popen([npm, "run", "dev"], cwd=web)
    print("\nFrontend : http://localhost:5173\nAPI      : http://localhost:8000/docs\nCtrl+C to stop.")
    try:
        while backend.poll() is None and frontend.poll() is None:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for p in (frontend, backend):
            if p.poll() is None:
                p.terminate()
        print("Stopped.")


if __name__ == "__main__":
    main()
