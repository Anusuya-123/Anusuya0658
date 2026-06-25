"""
Database connection handling using Motor (async MongoDB driver).
"""
import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "flashcards")

client = AsyncIOMotorClient(MONGODB_URI)
db = client[DATABASE_NAME]

users_collection = db["users"]
sets_collection = db["flashcard_sets"]
cards_collection = db["flashcards"]


async def ensure_indexes():
    """Create indexes needed for correctness / performance. Call once at startup."""
    await users_collection.create_index("email", unique=True)
    await sets_collection.create_index("user_id")
    await cards_collection.create_index("set_id")
