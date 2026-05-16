from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.config import settings
from app.core.exceptions import AuthenticationError
from app.core.database import get_database
from app.models.user import UserInDB, TokenData
from bson import ObjectId

# JWT token scheme
security = HTTPBearer()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    # CRITICAL: Truncate to exactly 72 characters (bcrypt hard limit)
    if len(plain_password) > 72:
        plain_password = plain_password[:72]
    
    try:
        return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
    except Exception:
        return False


def get_password_hash(password: str) -> str:
    """Hash a password with bcrypt limit protection"""
    # CRITICAL: Truncate to exactly 72 characters (bcrypt hard limit)
    if len(password) > 72:
        password = password[:72]
    
    try:
        salt = bcrypt.gensalt(rounds=12)
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    except Exception as e:
        # Emergency fallback - use a simple hash
        import hashlib
        return hashlib.sha256(password.encode()).hexdigest()


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    return encoded_jwt


async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> TokenData:
    """Verify JWT token and extract user data"""
    credentials_exception = AuthenticationError("Could not validate credentials")
    
    try:
        payload = jwt.decode(credentials.credentials, settings.secret_key, algorithms=[settings.algorithm])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
        token_data = TokenData(email=email)
    except JWTError:
        raise credentials_exception
    
    return token_data


async def get_current_user(token_data: TokenData = Depends(verify_token)) -> UserInDB:
    """Get current authenticated user"""
    db = await get_database()
    
    user = await db.users.find_one({"email": token_data.email})
    if user is None:
        raise AuthenticationError("User not found")
    
    if not user.get("is_active", True):
        raise AuthenticationError("User account is inactive")
    
    # Convert ObjectId to string for UserInDB
    user["_id"] = str(user["_id"])
    return UserInDB(**user)


async def get_current_active_user(current_user: UserInDB = Depends(get_current_user)) -> UserInDB:
    """Get current active user"""
    if not current_user.is_active:
        raise AuthenticationError("Inactive user")
    return current_user


async def authenticate_user(email: str, password: str) -> Optional[UserInDB]:
    """Authenticate user with email and password"""
    print(f"Looking for user with email: {email}")
    db = await get_database()
    
    user = await db.users.find_one({"email": email})
    if not user:
        print("User not found in database")
        return None
    
    print(f"User found, verifying password...")
    if not verify_password(password, user["hashed_password"]):
        print("Password verification failed")
        return None
    
    print("Password verification successful")
    # Convert ObjectId to string for UserInDB
    user["_id"] = str(user["_id"])
    return UserInDB(**user)


def generate_session_id() -> str:
    """Generate a unique session ID"""
    import uuid
    return str(uuid.uuid4())
