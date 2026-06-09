from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import APP_NAME, APP_VERSION, CORS_ORIGINS, LEGACY_CHAT_ENABLED
from app.routers import admin, ai, api_keys, auth, memory_graph, messenger, pages
from app.schemas.ai import ChatRequest
from database.database import SessionLocal, engine
from database.models import Base
from database.repositories.user_repository import ensure_admin_user


def _run_migrations() -> None:
    try:
        from alembic import command
        from alembic.config import Config

        root = Path(__file__).resolve().parent
        cfg = Config(str(root / "alembic.ini"))
        command.upgrade(cfg, "head")
    except Exception:
        Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    _run_migrations()
    db = SessionLocal()
    try:
        ensure_admin_user(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=APP_NAME,
    description="Локальный AI-ассистент Lewis: чат, память, мессенджер, админ-панель.",
    version=APP_VERSION,
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

origins = ["*"] if CORS_ORIGINS == "*" else [o.strip() for o in CORS_ORIGINS.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(pages.router)
app.include_router(auth.router)
app.include_router(messenger.router)
app.include_router(ai.router)
app.include_router(memory_graph.router)
app.include_router(admin.router)
app.include_router(api_keys.router)


@app.get("/api/health")
def health():
    return {
        "name": APP_NAME,
        "status": "online",
        "version": APP_VERSION,
    }


@app.post("/chat", tags=["legacy"], deprecated=True)
def legacy_chat(request: ChatRequest):
    """Устаревший endpoint. Используйте POST /api/ai/chat с JWT."""
    if not LEGACY_CHAT_ENABLED:
        raise HTTPException(
            status_code=410,
            detail="Endpoint отключён. Используйте POST /api/ai/chat с Authorization.",
        )
    raise HTTPException(
        status_code=410,
        detail="Legacy chat отключён в конфигурации.",
    )
