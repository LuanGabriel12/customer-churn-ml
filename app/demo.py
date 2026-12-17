
"""Read-only demo assets and aggregate, payload-free observability."""

import os
import threading
import time
from collections import deque
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse

from src.config import RAIZ_PROJETO

ASSETS = Path(__file__).parent / "web"
EVIDENCE = RAIZ_PROJETO / "reports" / "decision"
MONITORED = {
    ("GET", "/demo"), ("GET", "/demo/validation.json"), ("GET", "/health"),
    ("GET", "/model-info"), ("POST", "/predict"), ("POST", "/predict/batch"),
}
PREDICTIONS = {("POST", "/predict"), ("POST", "/predict/batch")}
MAX_BODY = 128 * 1024


class RouteTelemetry:
    """Process-local counters and durations. No request body, IP or ID retained."""

    def __init__(self, app, public=None, rate=45, clock=time.monotonic):
        self.app = app
        self.public = os.getenv("CHURN_PUBLIC_DEMO") == "1" if public is None else public
        self.rate = rate
        self.clock = clock
        self.timestamps = deque()
        self.lock = threading.Lock()
        self.stats = {route: [0, 0, 0., 0.] for _, route in MONITORED}

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        route = (scope["method"], scope["path"])
        if route not in MONITORED:
            return await self.app(scope, receive, send)
        start, status = self.clock(), 500

        async def capture(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        try:
            if self.public and route in PREDICTIONS:
                limited = False
                with self.lock:
                    while self.timestamps and start - self.timestamps[0] >= 60:
                        self.timestamps.popleft()
                    limited = len(self.timestamps) >= self.rate
                    if not limited:
                        self.timestamps.append(start)
                if limited:
                    return await JSONResponse(
                        {"detail": "Limite da demonstração atingido. Tente em instantes."},
                        status_code=429, headers={"Retry-After": "60"},
                    )(scope, receive, capture)
                body = bytearray()
                more = True
                while more:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        status = 499
                        return
                    chunk = message.get("body", b"")
                    if len(body) + len(chunk) > MAX_BODY:
                        return await JSONResponse(
                            {"detail": "Requisição acima do limite de 128 KiB."},
                            status_code=413,
                        )(scope, receive, capture)
                    body.extend(chunk)
                    more = message.get("more_body", False)
                original_receive = receive
                read = False

                async def replay():
                    nonlocal read
                    if read:
                        return await original_receive()
                    read = True
                    return {"type": "http.request", "body": bytes(body), "more_body": False}
                receive = replay
            return await self.app(scope, receive, capture)
        finally:
            elapsed = (self.clock() - start) * 1000
            with self.lock:
                entry = self.stats[route[1]]
                entry[0] += 1
                entry[1] += status >= 400
                entry[2] += elapsed
                entry[3] = max(entry[3], elapsed)

    def snapshot(self):
        with self.lock:
            return {
                path: dict(requests=n, errors=err, mean_ms=round(total / n, 3) if n else 0,
                           max_ms=round(maximum, 3))
                for path, (n, err, total, maximum) in self.stats.items()
            }


def install_demo(app):
    # Direct ASGI wrapper lets us share the same counters with the local diagnostics route.
    class Middleware(RouteTelemetry):
        def __init__(self, app):
            super().__init__(app)
            counters["instance"] = self

    counters = {}
    app.add_middleware(Middleware)

    @app.get("/", include_in_schema=False)
    def entrypoint():
        return RedirectResponse(url="/demo", status_code=307)

    @app.get("/demo", include_in_schema=False)
    def demo():
        return FileResponse(ASSETS / "index.html", media_type="text/html", headers={
            "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
            "X-Content-Type-Options": "nosniff",
        })

    @app.get("/demo/assets/{name}", include_in_schema=False)
    def assets(name: str):
        kinds = {"style.css": "text/css", "demo.js": "text/javascript"}
        if name not in kinds:
            raise HTTPException(404)
        return FileResponse(ASSETS / name, media_type=kinds[name])

    @app.get("/demo/validation.json", include_in_schema=False)
    def validation():
        path = EVIDENCE / "validation.json"
        if not path.is_file():
            raise HTTPException(503, "Relatório de validação indisponível.")
        return FileResponse(path, media_type="application/json")

    @app.get("/demo/validation.svg", include_in_schema=False)
    def validation_chart():
        return FileResponse(EVIDENCE / "validation_chart.svg", media_type="image/svg+xml")

    @app.get("/demo/metrics", include_in_schema=False)
    def telemetry():
        implementation = counters["instance"]
        if implementation.public:
            raise HTTPException(404)
        return JSONResponse({"routes": implementation.snapshot()})
