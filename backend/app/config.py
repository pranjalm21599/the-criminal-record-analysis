import os
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://cnas:cnas_password@localhost:5432/cnas"
    MONGO_URL: str = "mongodb://localhost:27017"
    MONGO_DB: str = "cnas"
    
    # Neo4j
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "cnas_password"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    
    # Service URLs
    NLP_SERVICE_URL: str = "http://localhost:8001"
    GRAPH_SERVICE_URL: str = "http://localhost:8002"
    ANALYSIS_SERVICE_URL: str = "http://localhost:8003"
    
    # Upload
    UPLOAD_DIR: str = "/app/uploads"
    MAX_FILE_SIZE: int = 52428800  # 50MB
    
    # App
    APP_NAME: str = "Criminal Network Analysis System"
    DEBUG: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()