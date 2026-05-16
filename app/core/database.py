from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings
from typing import Optional


class Database:
    client: Optional[AsyncIOMotorClient] = None
    database = None


async def get_database():
    return Database.database


async def connect_to_mongo():
    """Create database connection"""
    Database.client = AsyncIOMotorClient(settings.mongodb_url)
    Database.database = Database.client[settings.database_name]
    print(f"Connected to MongoDB: {settings.database_name}")


async def close_mongo_connection():
    """Close database connection"""
    if Database.client:
        Database.client.close()
        print("Disconnected from MongoDB")


async def create_indexes():
    """Create necessary indexes for collections"""
    db = Database.database
    
    # Users collection indexes
    await db.users.create_index("email", unique=True)
    await db.users.create_index("created_at")
    
    # Documents collection indexes
    await db.documents.create_index([("user_id", 1), ("created_at", -1)])
    await db.documents.create_index("filename")
    
    # Chats collection indexes
    await db.chats.create_index([("user_id", 1), ("created_at", -1)])
    await db.chats.create_index("session_id")
    
    print("Database indexes created successfully")
