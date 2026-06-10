"""FastAPI entrypoint for the Close-Trend backend.

Provider selection:
  * CLOSE_TREND_MOCK=1 (or --mock via run) forces the synthetic provider.
  * Otherwise, use Bloomberg if blpapi is importable and the Terminal is
    reachable; fall back to mock with a warning if not.
"""

from __future__ import annotations

import mimetypes
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# On Windows the registry often maps .js/.mjs to "text/plain" (or octet-stream).
# Browsers then refuse to execute an ES module <script type="module">
# ("Failed to load module script ... Strict MIME type checking"), leaving a
# blank page. Force the correct types so static serving works on any machine.
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/javascript", ".mjs")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")

from . import bloomberg
from .cache import TTLCache
from .contracts import CONTRACTS, DEFAULT_SYMBOLS
from .mock import MockProvider
from .models import (
    ContractInfo,
    ContractsResponse,
    HealthResponse,
    StudyRequest,
    StudyResponse,
)
from .service import request_cache_key, run_study

app = FastAPI(title="Close-Trend", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_cache = TTLCache(ttl_seconds=300.0)


def _force_mock() -> bool:
    return os.environ.get("CLOSE_TREND_MOCK", "").strip() in {"1", "true", "True"}


def get_provider():
    """Pick a data provider, falling back to mock when Bloomberg is unavailable."""
    if _force_mock():
        return MockProvider()
    if bloomberg.blpapi_available():
        try:
            provider = bloomberg.BloombergProvider()
            health = provider.health()
            if health["bloomberg_connected"]:
                return provider
        except Exception:  # noqa: BLE001
            pass
    return MockProvider()


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    if _force_mock() or not bloomberg.blpapi_available():
        return HealthResponse(**MockProvider().health())
    try:
        return HealthResponse(**bloomberg.BloombergProvider().health())
    except Exception as exc:  # noqa: BLE001
        h = MockProvider().health()
        h["detail"] = f"Falling back to mock: {exc}"
        return HealthResponse(**h)


@app.get("/api/contracts", response_model=ContractsResponse)
def contracts() -> ContractsResponse:
    return ContractsResponse(
        default_symbols=DEFAULT_SYMBOLS,
        contracts=[
            ContractInfo(
                symbol=c.symbol,
                bloomberg=c.bloomberg,
                name=c.name,
                tick_size=c.tick_size,
            )
            for c in CONTRACTS.values()
        ],
    )


@app.post("/api/study", response_model=StudyResponse)
def study(req: StudyRequest) -> StudyResponse:
    provider = get_provider()
    key = request_cache_key(req, provider.mode)
    try:
        data = _cache.get_or_compute(key, lambda: run_study(provider, req))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return StudyResponse(**data)


# Serve the pre-built frontend (frontend/dist) so the app can run with only
# Python -- no Node / build step on the host. Mounted last so it doesn't
# shadow the /api routes above; html=True falls back to index.html.
_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _DIST.is_dir():
    app.mount("/", StaticFiles(directory=str(_DIST), html=True), name="frontend")
