from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import ai, appointments, auth, documents, profile, sharing, timeline
from app.core.config import settings
import app.models  # noqa: F401  (registers tables)


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield


app = FastAPI(title="CareBridge AI", version="0.1.0", lifespan=lifespan,
              description="Organizational and educational tool. Not a substitute for professional medical advice.")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins.split(","),
                   allow_methods=["*"], allow_headers=["*"])

api = APIRouter(prefix="/api")
for r in (auth.router, ai.router, documents.router, appointments.router, timeline.router, profile.router, sharing.router):
    api.include_router(r)
app.include_router(api)


@app.get("/health")
def health():
    return {"status": "ok"}
