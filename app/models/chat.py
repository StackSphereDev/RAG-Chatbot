from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator
from bson import ObjectId
from app.models.user import PyObjectId


class ChatMessage(BaseModel):
    role: str = Field(..., pattern="^(user|assistant)$")
    content: str = Field(..., min_length=1)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[dict] = None


class ChatSession(BaseModel):
    id: Optional[str] = None
    title: str = Field(..., min_length=1, max_length=200)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    message_count: int = 0


class ChatCreate(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: Optional[str] = None
    document_id: Optional[str] = None


class ChatResponse(BaseModel):
    model_config = {
        'json_encoders': {ObjectId: str}
    }
    
    id: str
    session_id: str
    user_message: str
    assistant_response: str
    context_sources: List[dict] = []
    created_at: datetime


class ChatHistory(BaseModel):
    session: ChatSession
    messages: List[ChatMessage]


class ChatSessionList(BaseModel):
    sessions: List[ChatSession]
    total: int
    page: int
    per_page: int


class ChatInDB(BaseModel):
    model_config = {
        'populate_by_name': True,
        'json_encoders': {ObjectId: str}
    }
    
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    user_id: PyObjectId
    session_id: str
    user_message: str
    assistant_response: str
    context_sources: List[dict] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ChatSessionInDB(BaseModel):
    model_config = {
        'populate_by_name': True,
        'json_encoders': {ObjectId: str}
    }
    
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    user_id: PyObjectId
    session_id: str
    title: str
    message_count: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
