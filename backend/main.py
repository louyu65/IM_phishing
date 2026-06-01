from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.database import init_db
from backend.routers import admin, phish


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="IM Phishing Drill", lifespan=lifespan)

app.include_router(phish.router)
app.include_router(admin.router)
