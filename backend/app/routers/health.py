from fastapi import APIRouter
from app.db.postgres import SessionLocal
from app.db.mongo import get_mongo_client
from app.db.redis_client import get_redis_client
from app.config import settings
import httpx

router = APIRouter(prefix="", tags=["health"])


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    checks = {}
    
    # PostgreSQL
    try:
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        checks["postgres"] = "connected"
    except Exception as e:
        checks["postgres"] = f"error: {str(e)}"
    
    # MongoDB
    try:
        client = get_mongo_client()
        client.admin.command('ping')
        checks["mongodb"] = "connected"
    except Exception as e:
        checks["mongodb"] = f"error: {str(e)}"
    
    # Redis
    try:
        redis = get_redis_client()
        redis.ping()
        checks["redis"] = "connected"
    except Exception as e:
        checks["redis"] = f"error: {str(e)}"
    
    # Dependent services
    async with httpx.AsyncClient(timeout=5.0) as client:
        # NLP Service
        try:
            resp = await client.get(f"{settings.NLP_SERVICE_URL}/health")
            checks["nlp_service"] = "connected" if resp.status_code == 200 else f"error: {resp.status_code}"
        except Exception as e:
            checks["nlp_service"] = f"unavailable: {str(e)}"
        
        # Graph Service
        try:
            resp = await client.get(f"{settings.GRAPH_SERVICE_URL}/health")
            checks["graph_service"] = "connected" if resp.status_code == 200 else f"error: {resp.status_code}"
        except Exception as e:
            checks["graph_service"] = f"unavailable: {str(e)}"
        
        # Analysis Service
        try:
            resp = await client.get(f"{settings.ANALYSIS_SERVICE_URL}/health")
            checks["analysis_service"] = "connected" if resp.status_code == 200 else f"error: {resp.status_code}"
        except Exception as e:
            checks["analysis_service"] = f"unavailable: {str(e)}"
    
    all_healthy = all(v == "connected" for v in checks.values())
    
    return {
        "status": "healthy" if all_healthy else "degraded",
        "service": "backend",
        "port": 8000,
        "checks": checks
    }