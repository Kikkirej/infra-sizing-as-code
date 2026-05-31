from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import catalogue, deployments

REPO_ROOT = Path(os.environ.get("REPO_ROOT", "."))
GATEWAY_PORT = os.environ.get("GATEWAY_PORT", "8080")


@asynccontextmanager
async def lifespan(app: FastAPI):
    products_json = REPO_ROOT / "infra" / "products.json"
    if not products_json.exists() or products_json.stat().st_size == 0:
        raise RuntimeError(
            f"infra/products.json not found at {products_json} — check REPO_ROOT"
        )
    yield


app = FastAPI(title="Deployment Composer", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5174",
        f"http://localhost:{GATEWAY_PORT}",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(catalogue.router, prefix="/api")
app.include_router(deployments.router, prefix="/api")
