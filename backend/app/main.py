from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.db.postgres import init_db
from app.db.mongo import close_mongo_client
from app.db.redis_client import close_redis_client
from app.routers import cases, upload, records, health
from app.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    init_db()
    yield
    # Shutdown
    close_mongo_client()
    close_redis_client()


app = FastAPI(
    title=settings.APP_NAME,
    description="Criminal Network Analysis System - Backend & Ingestion Service",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router)
app.include_router(cases.router)
app.include_router(upload.router)
app.include_router(records.router)


@app.get("/")
def root():
    return {
        "service": "Criminal Network Analysis System - Backend",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }