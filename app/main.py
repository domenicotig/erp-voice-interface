from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.db.session import engine, get_db
from app.db.models import Base
from app.db.session import AsyncSessionLocal
from app.db.seed_config import seed_action_configs

from app.catalog.registry import build_registry

from app.routers.conversations import router as conv_router
from app.routers.catalog import router as catalog_router
from app.routers.admin_config import router as admin_router
from app.routers.routing import router as routing_router
from app.routers.chat import router as chat_router
from app.services.ollama_client import OllamaClient

@asynccontextmanager
async def lifespan(app: FastAPI):
    # crea tabelle all'avvio (MVP)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    app.state.registry = build_registry()
    app.state.ollama = OllamaClient()

    async with AsyncSessionLocal() as db:
        await seed_action_configs(db)

    yield

app = FastAPI(lifespan=lifespan)
app.include_router(conv_router)
app.include_router(catalog_router)
app.include_router(admin_router)
app.include_router(routing_router)
app.include_router(chat_router)

@app.get("/health")
async def health():
    return {"ok": True}

@app.get("/db-check")
async def db_check(db: AsyncSession = Depends(get_db)):
    # query semplice
    r = await db.execute(text("SELECT 1"))
    return {"db": r.scalar_one()}


'''from fastapi import FastAPI
from contextlib import asynccontextmanager

from app.db.session import engine
from app.db.models import Base
from app.routers.chat import router as chat_router
from app.routers.admin_catalog import router as admin_router

from app.services.llm import build_llm
from app.services.erp_client import FakeERPClient
from app.actions.registry import build_actions
from app.services.orchestrator import Orchestrator
from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.db.seed import seed_dev
from app.services.catalog import CatalogService


@asynccontextmanager
async def lifespan(app: FastAPI):
    # STARTUP: init DB schema
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    if settings.app_env == 'dev':
        async with AsyncSessionLocal() as db:
            await seed_dev(db)


    # init singletons applicativi e mettili nello state dell'app
    erp_client = FakeERPClient()
    llm = build_llm()
    actions = build_actions(erp_client)
    app.state.orchestrator = Orchestrator(llm=llm, actions=actions)
    app.state.catalog = CatalogService()

    yield

    # SHUTDOWN: (opzionale) cleanup risorse


app = FastAPI(
    title="ERP Voice Interface (Text MVP)",
    lifespan=lifespan,
)

app.include_router(chat_router)
app.include_router(admin_router)'''
