import os
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient

from app.core.local_db import LocalDatabase
from app.core.logger import logger

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parents[2]
LOCAL_DB_PATH = ROOT_DIR / "data" / "aerovariance.db"

USE_REMOTE_DB = False
client = None
db = None

mongo_uri = os.getenv("MONGODB_URI")
db_name = os.getenv("DATABASE_NAME", "urban_air_quality")

if mongo_uri:
    try:
        _client = MongoClient(
            mongo_uri,
            serverSelectionTimeoutMS=2500,
            connectTimeoutMS=2500,
            socketTimeoutMS=5000,
        )
        _client.admin.command("ping")
        client = _client
        db = _client[db_name]
        USE_REMOTE_DB = True
        logger.info(f"Connected to MongoDB database: {db_name}")
    except Exception as e:
        logger.warning(
            f"MongoDB unreachable ({type(e).__name__}: {e}). "
            f"Using persistent local SQLite store at {LOCAL_DB_PATH}"
        )

if db is None:
    db = LocalDatabase(LOCAL_DB_PATH)
    logger.info(f"Initialized local persistent database: {LOCAL_DB_PATH}")

# Ensure indexes for database query performance optimization
try:
    db["location_history"].create_index([("location", 1), ("timestamp", 1)])
    db["sensor_readings"].create_index([("station", 1), ("timestamp", 1)])
    db["sensor_readings"].create_index([("location_name", 1), ("datetimeLocal", -1)])
except Exception:
    pass
