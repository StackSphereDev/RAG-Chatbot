from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from bson import ObjectId
from app.models.user import PyObjectId


class DocumentBase(BaseModel):
    filename: str = Field(..., min_length=1, max_length=255)
    original_filename: str = Field(..., min_length=1, max_length=255)
    file_size: int = Field(..., gt=0)
    file_type: str = Field(..., min_length=1, max_length=50)
    content_summary: Optional[str] = None
    chunk_count: Optional[int] = None


class DocumentCreate(DocumentBase):
    user_id: PyObjectId


class DocumentChunk(BaseModel):
    text: str = Field(..., min_length=1)
    chunk_index: int = Field(..., ge=0)
    embedding: Optional[List[float]] = None
    metadata: Optional[dict] = None


class DocumentInDB(DocumentBase):
    model_config = {
        'populate_by_name': True,
        'json_encoders': {ObjectId: str}
    }
    
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    user_id: PyObjectId
    file_path: str
    processing_status: str = Field(default="pending")  # pending, processing, completed, failed
    processing_error: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class DocumentResponse(BaseModel):
    model_config = {
        'json_encoders': {ObjectId: str}
    }
    
    id: str
    filename: str
    original_filename: str
    file_size: int
    file_type: str
    processing_status: str
    content_summary: Optional[str]
    chunk_count: Optional[int]
    created_at: datetime
    updated_at: datetime


class DocumentList(BaseModel):
    documents: List[DocumentResponse]
    total: int
    page: int
    per_page: int
