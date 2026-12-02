from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.app.db.database import init_db
from app.routers import users


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="StalAuk API", version="0.1.0", lifespan=lifespan)
app.include_router(users.router)


@app.get("/", tags=["health"])
def root():
    return {"status": "ok"}
