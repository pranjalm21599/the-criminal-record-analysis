from pymongo import MongoClient
from app.config import settings

_client: MongoClient = None
_db = None


def get_mongo_client() -> MongoClient:
    global _client
    if _client is None:
        _client = MongoClient(settings.MONGO_URL)
    return _client


def get_mongo_db():
    global _db
    if _db is None:
        client = get_mongo_client()
        _db = client[settings.MONGO_DB]
    return _db


def close_mongo_client():
    global _client, _db
    if _client:
        _client.close()
        _client = None
        _db = None