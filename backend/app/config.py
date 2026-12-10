from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database (SQLite by default for lightweight low-spec deployment)
    DATABASE_URL: str = "sqlite:///./cnas.db"

    # Neo4j
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "cnas_password"

    # Unified internal service URL (all modules run in the same FastAPI process)
    NLP_SERVICE_URL: str = "http://127.0.0.1:8000"
    GRAPH_SERVICE_URL: str = "http://127.0.0.1:8000"
    ANALYSIS_SERVICE_URL: str = "http://127.0.0.1:8000"
    BACKEND_URL: str = "http://127.0.0.1:8000"

    # AI
    GEMINI_API_KEY: str = ""

    # Upload
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE: int = 52428800  # 50MB

    # App
    APP_NAME: str = "Criminal Network Analysis System"
    DEBUG: bool = True

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"


settings = Settings()