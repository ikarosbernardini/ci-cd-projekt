import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app import db


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Körs bara när servern startar (inte i enhetstesterna): skapar tabellen om den saknas
    db.init_db()
    yield


app = FastAPI(title="ci-cd-projekt", lifespan=lifespan)


class ItemIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)


@app.get("/health")
def health() -> dict[str, str]:
    """Används av tester, healthcheck och smoke test i driftsättningen."""
    # DEMO: bara i production, så att tester (DEPLOY_ENV=test eller osatt) passerar
    if os.environ.get("DEPLOY_ENV") == "production":
        raise HTTPException(status_code=500, detail="demo: trasig i production")
    return {"status": "ok"}


@app.get("/version")
def version() -> dict[str, str]:
    """GIT_SHA sätts som build arg i Dockerfile. Spårbarhet: körande container till commit."""
    return {"sha": os.environ.get("GIT_SHA", "dev")}


@app.post("/items", status_code=201)
def create_item(item: ItemIn) -> dict:
    return db.add_item(item.name)


@app.get("/items")
def get_items() -> list[dict]:
    return db.list_items()
