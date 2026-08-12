"""BillSplita FastAPI application entrypoint."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.db import init_db
from app.routes import router

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

app = FastAPI(
    title="BillSplita",
    description="Bill-splitting app with USD→NGN conversion and split history.",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.on_event("startup")
def on_startup() -> None:
    """Ensure the SQLite schema exists before serving requests."""
    init_db()


@app.get("/", summary="BillSplita UI")
def root() -> FileResponse:
    """Serve the BillSplita single-page frontend."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api", summary="API root")
def api_root() -> dict[str, object]:
    """Return a welcome payload listing available endpoints."""
    return {
        "message": "BillSplita API",
        "docs": "/docs",
        "endpoints": [
            {"method": "POST", "path": "/split-bill"},
            {"method": "POST", "path": "/convert-currency"},
            {"method": "GET", "path": "/history"},
        ],
    }
