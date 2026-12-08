import os
import signal
import subprocess
import sys
from time import sleep

port = os.getenv("PORT", "8501")
api_port = int(os.getenv("RETAIL_INTERNAL_API_PORT", "8000" if port != "8000" else "8001"))
env = {**os.environ, "RETAIL_FORECAST_API_URL": f"http://127.0.0.1:{api_port}"}
commands = [
    ["uvicorn", "api.main:app", "--host", "127.0.0.1", "--port", str(api_port)],
    # The public dashboard must accept traffic from the container ingress.
    # The internal forecast service remains loopback-only; private deployments
    # must use an authenticated TLS ingress and restrict direct container access.
    ["streamlit", "run", "app/app.py", f"--server.address={os.getenv('RETAIL_DASHBOARD_BIND', '0.0.0.0')}",  # nosec B104
     f"--server.port={port}", "--server.headless=true"],
]
processes = []


def handle_shutdown(_signal, _frame):
    raise SystemExit(0)


signal.signal(signal.SIGTERM, handle_shutdown)
signal.signal(signal.SIGINT, handle_shutdown)
try:
    for command in commands:
        processes.append(subprocess.Popen([sys.executable, "-m", *command], env=env))
    while all(process.poll() is None for process in processes):
        sleep(0.5)
    raise SystemExit(next(process.returncode for process in processes if process.returncode is not None) or 1)
finally:
    for process in processes:
        if process.poll() is None:
            process.terminate()
    for process in processes:
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

