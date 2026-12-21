from contextlib import asynccontextmanager
from pathlib import Path
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.db.database import init_db
from app.routers import auction, users

ICONS_DIR = eval(os.getenv("ICON_DIR"))
if not ICONS_DIR.is_dir():
    ICONS_DIR = Path(__file__).resolve().parents[3] / "stalzone-database-main" / "global" / "icons"


@asynccontextmanager
async def lifespan(app: FastAPI):
    '''Инициализирует базу данных при старте приложения и завершает работу при остановке.'''
    init_db()
    yield


app = FastAPI(title="StalAuk API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(users.router)
app.include_router(auction.router)

if ICONS_DIR.is_dir():
    app.mount("/icons", StaticFiles(directory=ICONS_DIR), name="icons")


@app.get("/", tags=["health"])
def root():
    '''Health-check: возвращает статус работы API.'''
    return {"status": "ok"}
