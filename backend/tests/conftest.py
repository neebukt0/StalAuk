import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

from backend.app.main import app
from backend.app.db import database
import backend.app.routers.auction as auction
import backend.app.routers.users as users

# The app mixes import styles (app.* and backend.app.*), so patch both module objects.
try:
    import app.routers.auction as auction_app
except ImportError:
    auction_app = auction
try:
    import app.routers.users as users_app
except ImportError:
    users_app = users


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "app.db"
    monkeypatch.setenv("JWT_SECRET", "test-secret")
    monkeypatch.setenv("ALGORITHM", "HS256")
    monkeypatch.setattr(database, "DB_PATH", db_path)
    for module in {auction, auction_app}:
        monkeypatch.setattr(module, "LOTS_CACHE", {})
        monkeypatch.setattr(module, "API_BASE", "https://api.test")
        monkeypatch.setattr(module, "CLIENT_ID", "cid")
        monkeypatch.setattr(module, "CLIENT_SECRET", "csecret")

    listing = [
        {
            "data": "/items/artefact/electrophysical/9nd0.json",
            "icon": "/icons/artefact/electrophysical/9nd0.png",
            "name": {"lines": {"ru": "Prismatic Crystal RU", "en": "Prismatic Crystal"}},
            "color": "DEFAULT",
        },
        {
            "data": "/items/weapon/rifle/test1.json",
            "icon": "/icons/weapon/rifle/test1.png",
            "name": {"lines": {"ru": "Test Rifle RU", "en": "Test Rifle"}},
            "color": "RANK_NEWBIE",
        },
    ]
    listing_path = tmp_path / "listing.json"
    listing_path.write_text(json.dumps(listing, ensure_ascii=False), encoding="utf-8")
    for module in {auction, auction_app}:
        monkeypatch.setattr(module, "LISTING", listing_path)

    database.init_db()
    with TestClient(app) as test_client:
        yield test_client
