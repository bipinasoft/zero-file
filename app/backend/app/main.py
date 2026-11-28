"""ZeroFile API – run with:  uvicorn app.main:app --reload"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from .config import get_settings
from .db import Base, SessionLocal, engine
from .models import User
from .routers import agent, auth, ca, filings, nilcheck, payments, staff

settings = get_settings()

DEMO_STAFF = [("9000000001", "Demo CA", "ca"), ("9000000002", "Demo Preparer", "preparer")]


def init_db():
    # Phase 1: create tables directly. Phase 2: switch to Alembic migrations.
    Base.metadata.create_all(bind=engine)
    if settings.seed_demo:
        with SessionLocal() as db:
            for phone, name, role in DEMO_STAFF:
                if not db.scalar(select(User).where(User.phone == phone)):
                    db.add(User(phone=phone, name=name, role=role))
            db.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="ZeroFile API",
    version="0.1.0",
    description="Nil & refund ITR filing with CA assistance and an AI agent.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (auth.router, nilcheck.router, filings.router, payments.router, ca.router, staff.router, agent.router):
    app.include_router(r, prefix="/api")


@app.get("/api/health")
def health():
    return {"status": "ok", "env": settings.env, "agent_engine": agent._llm.name}
