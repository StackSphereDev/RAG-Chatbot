from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class DocumentRating(BaseModel):
    skills: int = Field(..., ge=1, le=10, description="Skills rating (1-10)")
    projects: int = Field(..., ge=1, le=10, description="Projects rating (1-10)")
    experience: int = Field(..., ge=1, le=10, description="Experience rating (1-10)")
    education: int = Field(..., ge=1, le=10, description="Education rating (1-10)")
    overall_score: float = Field(..., ge=0, le=10, description="Overall weighted score")
    feedback: Optional[str] = Field(None, description="Detailed feedback for each category")
    analyzed_at: datetime = Field(default_factory=datetime.utcnow)

class RatingRequest(BaseModel):
    document_id: str = Field(..., description="Document ID to rate")
    force_refresh: bool = Field(False, description="Force re-analysis even if rating exists")

class RatingResponse(BaseModel):
    document_id: str
    rating: DocumentRating
    document_summary: str
    recommendations: List[str]
