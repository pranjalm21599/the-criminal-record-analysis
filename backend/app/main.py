from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.db.postgres import init_db
from app.routers import cases, upload, records, health
from app.routers.unified_services import router as unified_router, init_unified_services, close_unified_services
from app.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    init_unified_services()
    yield
    close_unified_services()


app = FastAPI(
    title=settings.APP_NAME,
    description="Criminal Network Analysis System - Unified API Service",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router)
app.include_router(cases.router)
app.include_router(upload.router)
app.include_router(records.router)
app.include_router(unified_router)


@app.get("/")
def root():
    return {
        "service": "Criminal Network Analysis System - Unified API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }