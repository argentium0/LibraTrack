"""MongoDB client connection and cached deployment capability helpers."""

from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from config import Config

_client: MongoClient | None = None
_deployment_cache: dict | None = None


def get_client(uri: str | None = None) -> MongoClient:
    """Return a shared PyMongo MongoClient instance."""
    global _client
    target_uri = uri or Config.MONGO_URI
    if uri:
        return MongoClient(target_uri, serverSelectionTimeoutMS=5000)
    if _client is None:
        _client = MongoClient(target_uri, serverSelectionTimeoutMS=5000)
    return _client


def get_db(db_name: str | None = None, uri: str | None = None) -> Database:
    """Return the configured LibraTrack MongoDB database."""
    client = get_client(uri)
    return client[db_name or Config.MONGO_DB_NAME]


def get_deployment_info(client: MongoClient | None = None, refresh: bool = False) -> dict:
    """Inspect whether MongoDB is standalone, a replica set, or sharded (cached)."""
    global _deployment_cache
    if client is None and _deployment_cache is not None and not refresh:
        return _deployment_cache

    c = client or get_client()
    try:
        hello = c.admin.command("hello")
        if hello.get("setName"):
            info = {
                "mode": "replica_set",
                "replica_set": hello["setName"],
                "transactions_supported": True,
            }
        elif hello.get("msg") == "isdbgrid":
            info = {
                "mode": "sharded",
                "replica_set": None,
                "transactions_supported": True,
            }
        else:
            info = {
                "mode": "standalone",
                "replica_set": None,
                "transactions_supported": False,
            }
    except PyMongoError as exc:
        info = {
            "mode": "unreachable",
            "replica_set": None,
            "transactions_supported": False,
            "error": str(exc),
        }

    if client is None:
        _deployment_cache = info
    return info


def supports_transactions(client: MongoClient | None = None) -> bool:
    """Return True if the active MongoDB deployment supports multi-document transactions."""
    return bool(get_deployment_info(client).get("transactions_supported", False))
