from contextlib import asynccontextmanager

from fastapi import FastAPI

import app.models  # noqa: F401  (register models before create_all)
from app.api import monitors
from app.config import settings
from app.db import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Dev convenience: create tables on startup. Prod will use Alembic migrations.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.include_router(monitors.router)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name}