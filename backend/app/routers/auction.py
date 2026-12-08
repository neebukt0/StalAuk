import json
import os
from pathlib import Path
from typing import Annotated, Any

import httpx
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from backend.app.routers.users import ConnectionDep, optional_auth

load_dotenv()

router = APIRouter(prefix="/auction", tags=["auction"])

REGIONS = {"RU", "EU", "NA", "SEA", "NEA"}
API_BASE = os.getenv("STALZONE_API_URL").rstrip("/")
CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")

LISTING = (
    Path(__file__).resolve().parents[3]
    / "stalzone-database-main"
    / "global"
    / "listing.json"
)


class ItemRequest(BaseModel):
    name: str


OptionalUser = Annotated[dict[str, Any] | None, Depends(optional_auth)]


def _normalize_region(region: str) -> str:
    value = region.upper()
    if value not in REGIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown region: {region}. Available: {', '.join(sorted(REGIONS))}",
        )
    return value


def _auth_headers() -> dict[str, str]:
    if not CLIENT_ID or not CLIENT_SECRET:
        raise HTTPException(
            status_code=500,
            detail="CLIENT_ID and CLIENT_SECRET must be set in .env",
        )
    return {"Client-Id": CLIENT_ID, "Client-Secret": CLIENT_SECRET}


def find_item(name: str) -> dict:
    query = name.strip().casefold()
    if not query:
        raise HTTPException(status_code=400, detail="name must not be empty")

    with LISTING.open(encoding="utf-8") as file:
        listing = json.load(file)

    for entry in listing:
        names = (entry.get("name") or {}).get("lines") or {}
        values = [value.casefold() for value in names.values() if isinstance(value, str)]
        if any(query in value for value in values):
            return {
                "id": Path(entry.get("data") or "").stem,
                "name": names.get("ru") or names.get("en"),
                "icon": entry.get("icon"),
                "color": entry.get("color"),
            }

    raise HTTPException(status_code=404, detail="Item not found")


def _user_id(user: dict[str, Any] | None) -> int | None:
    return user["id"] if user else None


def _save_search(
    connection,
    user_id: int | None,
    query: str,
    item: dict,
    region: str,
) -> None:
    connection.execute(
        """
        DELETE FROM search_history
        WHERE user_id IS ? AND item_id = ? AND region = ?
        """,
        (user_id, item["id"], region),
    )
    connection.execute(
        """
        INSERT INTO search_history (user_id, query, item_id, item_name, icon, region)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (user_id, query, item["id"], item["name"], item.get("icon"), region),
    )
    connection.commit()


@router.get("/item", summary="Get item by name")
def get_item(name: str = Query(..., min_length=1)):
    return find_item(name)


@router.post("/item", summary="Get item by name")
def post_item(payload: ItemRequest):
    return find_item(payload.name)


@router.get("/history", summary="Recently searched items")
def get_history(
    connection: ConnectionDep,
    user: OptionalUser,
    limit: int = Query(10, ge=1, le=50),
):
    rows = connection.execute(
        """
        SELECT id, query, item_id, item_name, icon, region, created_at
        FROM search_history
        WHERE user_id IS ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (_user_id(user), limit),
    ).fetchall()
    return {"items": [dict(row) for row in rows]}


@router.get("/lots", summary="Active auction lots by item name")
async def get_lots(
    connection: ConnectionDep,
    user: OptionalUser,
    name: str = Query(..., min_length=1),
    region: str = Query("EU", description="RU, EU, NA, SEA or NEA"),
    limit: int = Query(20, ge=1, le=50),
):
    item = find_item(name)
    normalized = _normalize_region(region)
    _save_search(connection, _user_id(user), name.strip(), item, normalized)
    params = {"limit": limit, "additional": "false"}

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(
                f"{API_BASE}/{normalized.lower()}/auction/{item['id']}/lots",
                headers=_auth_headers(),
                params=params,
            )
    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=502,
            detail=f"Stalzone API request failed: {error}",
        ) from error

    if response.status_code == 404:
        raise HTTPException(status_code=404, detail="Lots not found")
    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail=f"Stalzone API returned {response.status_code}",
        )

    data = response.json()
    return {
        "region": normalized,
        "item": item,
        "total": data.get("total", 0),
        "lots": data.get("lots", []),
    }
