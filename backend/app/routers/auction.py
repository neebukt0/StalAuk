import asyncio
import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException, Query

load_dotenv()

router = APIRouter(prefix="/auction", tags=["auction"])

API_BASE = os.getenv("STALZONE_API_URL", "https://eapi.stalzone.net").rstrip("/")
CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")

DEFAULT_DATA_ROOT = Path(__file__).resolve().parents[3] / "stalzone-database-main"
DATA_ROOT = Path(os.getenv("ITEMS_DB_PATH", DEFAULT_DATA_ROOT))

REGIONS = {"RU", "EU", "NA", "SEA", "NEA"}
SORT_FIELDS = "time_created|time_left|current_price|buyout_price"


def _auth_headers() -> dict[str, str]:
    if not CLIENT_ID or not CLIENT_SECRET:
        raise HTTPException(
            status_code=500,
            detail="CLIENT_ID and CLIENT_SECRET must be set in .env",
        )
    return {"Client-Id": CLIENT_ID, "Client-Secret": CLIENT_SECRET}


def _normalize_region(region: str) -> str:
    value = region.upper()
    if value not in REGIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown region: {region}. Available: {', '.join(sorted(REGIONS))}",
        )
    return value


def _normalize_item(item: str) -> str:
    if not item.isalnum():
        raise HTTPException(status_code=400, detail="Invalid item id")
    return item


def _realm(region: str) -> str:
    return "ru" if region == "RU" else "global"


@lru_cache(maxsize=4)
def _load_items(region: str) -> dict[str, dict[str, Any]]:
    path = DATA_ROOT / _realm(region) / "listing.json"
    if not path.exists():
        return {}

    with path.open(encoding="utf-8") as file:
        listing = json.load(file)

    items: dict[str, dict[str, Any]] = {}
    for entry in listing:
        item_id = Path(entry.get("data") or "").stem
        if not item_id:
            continue

        lines = (entry.get("name") or {}).get("lines") or {}
        name = lines.get("ru") if region == "RU" else lines.get("en")
        items[item_id] = {
            "id": item_id,
            "name": name or lines.get("en") or lines.get("ru") or item_id,
            "icon": entry.get("icon"),
            "color": entry.get("color"),
        }
    return items


def _item_info(region: str, item_id: str) -> dict[str, Any]:
    info = _load_items(region).get(item_id)
    if info:
        return info

    for fallback in ("EU", "RU"):
        if fallback != region:
            info = _load_items(fallback).get(item_id)
            if info:
                return info
    return {"id": item_id}


async def _get_json(
    client: httpx.AsyncClient,
    path: str,
    params: dict[str, Any] | None = None,
) -> Any:
    try:
        response = await client.get(
            f"{API_BASE}/{path.lstrip('/')}",
            headers=_auth_headers(),
            params=params,
        )
    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=502,
            detail=f"Stalzone API request failed: {error}",
        ) from error

    if response.status_code >= 400:
        code = response.status_code if response.status_code in (400, 404) else 502
        raise HTTPException(
            status_code=code,
            detail=f"Stalzone API returned {response.status_code}",
        )
    return response.json()


def _lots_params(
    offset: int,
    limit: int,
    sort: str,
    order: str,
    additional: bool,
) -> dict[str, Any]:
    return {
        "offset": offset,
        "limit": limit,
        "sort": sort,
        "order": order,
        "additional": "true" if additional else "false",
    }


async def _fetch_lots(
    client: httpx.AsyncClient,
    region: str,
    item_id: str,
    params: dict[str, Any],
) -> dict[str, Any]:
    return await _get_json(
        client,
        f"{region.lower()}/auction/{item_id}/lots",
        params,
    )


@router.get("/regions", summary="List available regions")
async def list_regions():
    async with httpx.AsyncClient(timeout=15) as client:
        return await _get_json(client, "regions")


@router.get("/{region}/items", summary="List items of a region")
def list_region_items(
    region: str,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=0, le=200),
):
    normalized = _normalize_region(region)
    items = list(_load_items(normalized).values())
    return {
        "region": normalized,
        "total": len(items),
        "items": items[offset : offset + limit],
    }


@router.get("/{region}/lots/{item}", summary="Active auction lots for an item")
async def item_lots(
    region: str,
    item: str,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=0, le=200),
    sort: str = Query("time_created", pattern=f"^({SORT_FIELDS})$"),
    order: str = Query("asc", pattern="^(asc|desc)$"),
    additional: bool = False,
):
    normalized = _normalize_region(region)
    item_id = _normalize_item(item)
    params = _lots_params(offset, limit, sort, order, additional)

    async with httpx.AsyncClient(timeout=15) as client:
        data = await _fetch_lots(client, normalized, item_id, params)

    return {
        "region": normalized,
        "item": _item_info(normalized, item_id),
        "total": data.get("total", 0),
        "lots": data.get("lots", []),
    }


@router.get("/{region}/history/{item}", summary="Price history for an item")
async def item_history(
    region: str,
    item: str,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=0, le=200),
    additional: bool = False,
):
    normalized = _normalize_region(region)
    item_id = _normalize_item(item)
    params = {
        "offset": offset,
        "limit": limit,
        "additional": "true" if additional else "false",
    }

    async with httpx.AsyncClient(timeout=15) as client:
        data = await _get_json(
            client,
            f"{normalized.lower()}/auction/{item_id}/history",
            params,
        )

    return {
        "region": normalized,
        "item": _item_info(normalized, item_id),
        "total": data.get("total", 0),
        "prices": data.get("prices", []),
    }


@router.get("/{region}", summary="Auction of a region")
async def region_auction(
    region: str,
    item: str | None = Query(None, description="Only this item, e.g. y1q9"),
    item_offset: int = Query(0, ge=0),
    item_limit: int = Query(10, ge=1, le=25),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=0, le=200),
    sort: str = Query("time_created", pattern=f"^({SORT_FIELDS})$"),
    order: str = Query("asc", pattern="^(asc|desc)$"),
    additional: bool = False,
):
    normalized = _normalize_region(region)
    available_items = _load_items(normalized)

    if item:
        targets = [_normalize_item(item)]
    else:
        ids = list(available_items)
        if not ids:
            raise HTTPException(
                status_code=503,
                detail="Items database is not available; pass ?item=<id>",
            )
        targets = ids[item_offset : item_offset + item_limit]

    params = _lots_params(offset, limit, sort, order, additional)

    async with httpx.AsyncClient(timeout=15) as client:
        results = await asyncio.gather(
            *(_fetch_lots(client, normalized, target, params) for target in targets),
            return_exceptions=True,
        )

    lots: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    total = 0

    for target, result in zip(targets, results):
        if isinstance(result, BaseException):
            detail = getattr(result, "detail", None) or str(result)
            errors.append({"item": target, "error": str(detail)})
            continue

        total += result.get("total", 0)
        info = _item_info(normalized, target)
        for lot in result.get("lots", []):
            lots.append({**lot, "item": info})

    return {
        "region": normalized,
        "items_requested": len(targets),
        "total": total,
        "lots": lots,
        "errors": errors,
    }


