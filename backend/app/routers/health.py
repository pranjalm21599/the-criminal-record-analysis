from fastapi import APIRouter
from sqlalchemy import text
from neo4j import GraphDatabase
from app.db.postgres import SessionLocal
from app.config import settings

router = APIRouter(prefix="", tags=["health"])


@router.get("/health")
async def health_check():
    """Unified health check endpoint."""
    checks = {}

    # SQLite / SQL database
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        checks["database"] = "connected"
    except Exception as e:
        checks["database"] = f"error: {str(e)}"

    # Neo4j
    try:
        driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
        )
        with driver.session() as session:
            session.run("RETURN 1")
        driver.close()
        checks["neo4j"] = "connected"
    except Exception as e:
        checks["neo4j"] = f"error: {str(e)}"

    all_healthy = all(v == "connected" for v in checks.values())

    return {
        "status": "healthy" if all_healthy else "degraded",
        "service": "api",
        "port": 8000,
        "checks": checks,
    }