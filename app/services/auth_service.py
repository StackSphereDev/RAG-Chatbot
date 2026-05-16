from datetime import datetime
from typing import Optional
from app.core.database import get_database
from app.models.user import UserCreate, UserInDB, UserUpdate
from app.utils.auth_new import get_password_hash, authenticate_user, create_access_token
from app.core.exceptions import AuthenticationError
from bson import ObjectId


class AuthService:
    @staticmethod
    async def create_user(user_data: UserCreate) -> UserInDB:
        """Create a new user"""
        db = await get_database()
        
        # Check if user already exists
        existing_user = await db.users.find_one({"email": user_data.email})
        if existing_user:
            raise AuthenticationError("Email already registered")
        
        # Hash password (truncate to 72 chars for bcrypt limit)
        password = user_data.password
        if len(password) > 72:
            password = password[:72]
        hashed_password = get_password_hash(password)
        
        # Create user document
        user_doc = {
            "email": user_data.email,
            "full_name": user_data.full_name,
            "hashed_password": hashed_password,
            "is_active": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        # Insert user
        result = await db.users.insert_one(user_doc)
        
        # Get created user
        created_user = await db.users.find_one({"_id": result.inserted_id})
        
        # Convert ObjectId to string for UserInDB
        created_user["_id"] = str(created_user["_id"])
        
        return UserInDB(**created_user)
    
    @staticmethod
    async def authenticate_user(email: str, password: str) -> Optional[UserInDB]:
        """Authenticate user and return user if valid"""
        return await authenticate_user(email, password)
    
    @staticmethod
    async def login_user(email: str, password: str) -> dict:
        """Login user and return access token"""
        print(f"Login attempt for email: {email}")
        
        user = await AuthService.authenticate_user(email, password)
        if not user:
            print("Authentication failed: user not found or invalid password")
            raise AuthenticationError("Invalid email or password")
        
        if not user.is_active:
            print("Authentication failed: user account is inactive")
            raise AuthenticationError("User account is inactive")
        
        print(f"Authentication successful for user: {user.email}")
        
        # Create access token
        access_token = create_access_token(data={"sub": user.email})
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": user
        }
    
    @staticmethod
    async def get_user_by_email(email: str) -> Optional[UserInDB]:
        """Get user by email"""
        db = await get_database()
        
        user = await db.users.find_one({"email": email})
        if user:
            # Convert ObjectId to string for UserInDB
            user["_id"] = str(user["_id"])
            return UserInDB(**user)
        return None
    
    @staticmethod
    async def update_user(user_id: str, user_data: UserUpdate) -> Optional[UserInDB]:
        """Update user information"""
        db = await get_database()
        
        # Prepare update data
        update_data = {"updated_at": datetime.utcnow()}
        if user_data.full_name:
            update_data["full_name"] = user_data.full_name
        
        # Update user
        result = await db.users.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": update_data}
        )
        
        if result.matched_count == 0:
            return None
        
        # Get updated user
        updated_user = await db.users.find_one({"_id": ObjectId(user_id)})
        if updated_user:
            # Convert ObjectId to string for UserInDB
            updated_user["_id"] = str(updated_user["_id"])
            return UserInDB(**updated_user)
        return None
    
    @staticmethod
    async def deactivate_user(user_id: str) -> bool:
        """Deactivate user account"""
        db = await get_database()
        
        result = await db.users.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"is_active": False, "updated_at": datetime.utcnow()}}
        )
        
        return result.matched_count > 0
