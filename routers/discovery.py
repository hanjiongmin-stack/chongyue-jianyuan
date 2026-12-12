"""Serve one shared snapshot. Visitors cannot initiate a paid search."""
import asyncio
import json
import time
from pathlib import Path

import httpx
from fastapi import APIRouter
from fastapi.responses import HTMLResponse, JSONResponse

ROOT = Path(__file__).resolve().parents[1]
FEED = "https://raw.githubusercontent.com/hanjiongmin-stack/chongyue-jianyuan/discovery-data/discovery.json"
router = APIRouter()
_snapshot = json.loads((ROOT / "content/discovery.json").read_text(encoding="utf-8"))
_refresh_at = 0.0
_lock = asyncio.Lock()


@router.get("/discover", response_class=HTMLResponse)
async def discovery_page():
    return (ROOT / "static/discover.html").read_text(encoding="utf-8")


def valid(data):
    if not isinstance(data, dict) or not isinstance(data.get("updated"), str):
        return False
    rows = data.get("items")
    if not isinstance(rows, list) or not 3 <= len(rows) <= 100:
        return False
    fields = ("section", "tag", "title", "url", "description", "meta", "source")
    for row in rows:
        if not isinstance(row, dict) or not all(isinstance(row.get(k), str) for k in fields):
            return False
        if row["section"] == "ai" and not isinstance(row.get("date"), str):
            return False
        if not row["url"].startswith("https://"):
            return False
    return {row["section"] for row in rows} == {"free", "ai", "oss"}


@router.get("/api/v1/discovery")
async def discovery_feed():
    global _snapshot, _refresh_at
    if time.monotonic() >= _refresh_at:
        async with _lock:
            if time.monotonic() >= _refresh_at:
                _refresh_at = time.monotonic() + 300
                try:
                    async with httpx.AsyncClient(timeout=4) as client:
                        response = await client.get(FEED)
                        response.raise_for_status()
                        data = response.json()
                    if valid(data) and data["updated"] >= _snapshot["updated"]:
                        _snapshot = data
                        _refresh_at = time.monotonic() + 1800
                except (httpx.HTTPError, ValueError):
                    pass  # Keep the previous snapshot with its original timestamp.
    return JSONResponse(_snapshot, headers={"Cache-Control": "public, max-age=120"})
