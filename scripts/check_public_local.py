"""Smoke-test public mode on loopback, optionally against a disposable container."""
import argparse
import http.client
import json
import math
import os
from pathlib import Path
import socket
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def request(port, path, status, payload=None):
    start = time.perf_counter()
    with_socket = http.client.HTTPConnection(HOST, port, timeout=10)
    try:
        with_socket.request("GET" if payload is None else "POST", path, payload,
                            {"Content-Type": "application/json"})
        response = with_socket.getresponse()
        body = response.read()
        require(response.status == status, f"{path}: expected {status}, got {response.status}")
        if status == 307:
            require(response.getheader("Location") == "/demo", "Incorrect demo redirect")
        if status == 429:
            require(response.getheader("Retry-After") == "60", "Missing retry guidance")
        if path == "/health":
            require(json.loads(body)["modelo_carregado"] is True, "Model not loaded")
        if path == "/demo":
            require("text/html" in response.getheader("Content-Type", ""), "Demo is not HTML")
        if path == "/predict/batch" and status == 200:
            require(json.loads(body)["total_clientes"] == 100, "Incomplete prediction batch")
        return (time.perf_counter() - start) * 1000
    finally:
        with_socket.close()


def check(port):
    for path, status in [("/", 307), ("/demo", 200), ("/demo/metrics", 404),
                         ("/demo/validation.json", 200), ("/demo/validation.svg", 200),
                         ("/model-info", 200)]:
        request(port, path, status)
        print(path, status)
    single = (ROOT / "examples/profile-a.json").read_bytes()
    batch = json.dumps({"clientes": [json.loads(single)] * 100}).encode()
    request(port, "/predict", 200, single)  # Warm-up; counts toward the quota.
    for path, data in [("/predict", single), ("/predict/batch", batch)]:
        samples = sorted(request(port, path, 200, data) for _ in range(20))
        p95 = samples[math.ceil(.95 * len(samples)) - 1]
        print(f"{path} n={len(samples)} median_ms={statistics.median(samples):.2f} p95_ms={p95:.2f}")
    for number, (status, data) in enumerate([
        (422, b"{}"), (413, b" " * (128 * 1024 + 1)), (200, single),
        (200, single), (429, single),
    ], start=42):
        request(port, "/predict", status, data)
        print(f"prediction_request={number} status={status}")
    request(port, "/health", 200)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, help="Port of a fresh public-mode server on 127.0.0.1")
    args = parser.parse_args()
    if args.port is not None and not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    process = None
    port = args.port
    start = time.perf_counter()
    try:
        if port is None:
            with socket.socket() as sock:
                sock.bind((HOST, 0))
                port = sock.getsockname()[1]
            env = dict(os.environ, CHURN_PUBLIC_DEMO="1", OPENBLAS_NUM_THREADS="1",
                       OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
            process = subprocess.Popen([
                sys.executable, "-m", "uvicorn", "app.main:app", "--host", HOST,
                "--port", str(port), "--workers", "1", "--no-access-log",
            ], cwd=ROOT, env=env)
        deadline = start + 20
        while True:
            if process is not None and process.poll() is not None:
                raise RuntimeError(f"Local server exited: {process.returncode}")
            try:
                request(port, "/health", 200)
                break
            except (ConnectionRefusedError, ConnectionResetError, http.client.RemoteDisconnected):
                if time.perf_counter() >= deadline:
                    raise TimeoutError("Loopback server did not become ready")
                time.sleep(.1)
        if process is not None:
            print(f"local_ready_ms={round((time.perf_counter() - start) * 1000)}")
        check(port)
        if process is not None:
            info = Path(f"/proc/{process.pid}/status")
            if info.exists():
                print(next(line for line in info.read_text().splitlines() if line.startswith("VmHWM:")))
    finally:
        if process is not None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


if __name__ == "__main__":
    main()
