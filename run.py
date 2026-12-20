#!/usr/bin/env python3
"""
AgriLens 2 - Unified Server Launcher
Starts all servers: FastAPI backend + frontend static servers
"""
import os
import sys
import subprocess
import signal
import time
import threading
import re
from pathlib import Path

BLUE = '\033[94m'
RESET = '\033[0m'

ROOT = Path(__file__).resolve().parent
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT
BOAT_DIR = ROOT / "boat-headphones"

# Server configurations
SERVERS = [
    {
        "name": "FastAPI Backend",
        "command": [sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "5000", "--reload"],
        "cwd": BACKEND_DIR,
        "url": "http://127.0.0.1:5000",
        "health_endpoint": "/api/health",
    },
    {
        "name": "AgriLens Frontend",
        "command": [sys.executable, "-m", "http.server", "8080"],
        "cwd": FRONTEND_DIR,
        "url": "http://127.0.0.1:8080",
        "health_endpoint": "/AgriLens.html",
    },
    {
        "name": "Boat Headphones Demo",
        "command": [sys.executable, "-m", "http.server", "8081"],
        "cwd": BOAT_DIR,
        "url": "http://127.0.0.1:8081",
        "health_endpoint": "/index.html",
    },
]

processes = []
shutdown_event = threading.Event()


def signal_handler(signum, frame):
    print(f"\n\n{BLUE}Shutting down all servers...{RESET}")
    shutdown_event.set()
    for p in processes:
        if p.poll() is None:
            p.terminate()
    for p in processes:
        try:
            p.wait(timeout=3)
        except subprocess.TimeoutExpired:
            p.kill()
    print(f"{RESET}All servers stopped.")
    sys.exit(0)


signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)


def check_venv():
    """Check if virtual environment exists and activate it."""
    venv_python = ROOT / ".venv" / "Scripts" / "python.exe"
    if venv_python.exists():
        return str(venv_python)
    return sys.executable


def run_server(config, python_exe):
    """Run a single server and monitor its output."""
    cmd = config["command"].copy()
    if cmd[0] == sys.executable:
        cmd[0] = python_exe

    print(f"  Starting {config['name']} on {config['url']}...")
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=config["cwd"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        processes.append(proc)

        # Print output with prefix
        for line in proc.stdout:
            if shutdown_event.is_set():
                break
            print(f"  [{config['name']}] {line.rstrip()}")

        proc.wait()
    except Exception as e:
        print(f"  [{config['name']}] Error: {e}")


def highlight_port(url):
    """Return URL with port highlighted in blue."""
    port_match = re.search(r':(\d+)', url)
    if port_match:
        port = port_match.group(1)
        return url.replace(f':{port}', f':{BLUE}{port}{RESET}')
    return url


def wait_for_servers():
    """Wait for all servers to be ready."""
    import urllib.request
    import urllib.error

    print(f"\n{BLUE}Waiting for servers to start...{RESET}")
    max_wait = 30
    start_time = time.time()

    for config in SERVERS:
        raw_url = config["url"] + config["health_endpoint"]
        display_url = highlight_port(raw_url)
        ready = False
        while not ready and not shutdown_event.is_set():
            if time.time() - start_time > max_wait:
                print(f"  Timeout waiting for {config['name']}")
                break
            try:
                req = urllib.request.Request(raw_url, method="HEAD")
                urllib.request.urlopen(req, timeout=2)
                ready = True
                print(f"  {config['name']} ready at {display_url}")
            except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError):
                time.sleep(0.5)


def main():
    print("=" * 60)
    print(f"{BLUE}  AgriLens 2 - Starting All Servers{RESET}")
    print("=" * 60)

    # Check virtual environment
    python_exe = check_venv()
    if python_exe != sys.executable:
        print(f"Using virtual environment: {python_exe}")
    else:
        print("Using system Python (no .venv found)")

    # Install requirements if needed
    req_file = ROOT / "requirements.txt"
    if req_file.exists():
        print(f"\nInstalling/updating requirements...")
        subprocess.run([python_exe, "-m", "pip", "install", "-q", "-r", str(req_file)], check=False)

    print(f"\nStarting servers:")
    print("-" * 60)

    # Start all servers in threads
    threads = []
    for config in SERVERS:
        t = threading.Thread(target=run_server, args=(config, python_exe), daemon=True)
        t.start()
        threads.append(t)
        time.sleep(0.5)  # Stagger startup

    # Wait for servers to be ready
    wait_for_servers()

    print("-" * 60)
    print(f"\n{BLUE}All servers running!{RESET}")
    print(f"  Backend API:      http://127.0.0.1:{BLUE}5000{RESET}")
    print(f"  AgriLens Frontend: http://127.0.0.1:{BLUE}8080{RESET}/AgriLens.html")
    print(f"  Boat Demo:        http://127.0.0.1:{BLUE}8081{RESET}/index.html")
    print("\nPress Ctrl+C to stop all servers")
    print("=" * 60)

    # Keep main thread alive
    try:
        while not shutdown_event.is_set():
            time.sleep(1)
            # Check if any process died unexpectedly
            for p in processes:
                if p.poll() is not None:
                    print(f"\nWarning: A server process exited with code {p.returncode}")
    except KeyboardInterrupt:
        signal_handler(signal.SIGINT, None)


if __name__ == "__main__":
    main()