from fastapi import APIRouter, Depends, HTTPException, status
from app.models.rating import RatingRequest, RatingResponse
from app.services.rating_service import RatingService
from app.utils.auth_new import get_current_active_user
from bson import ObjectId

router = APIRouter()

@router.post("/analyze", response_model=RatingResponse)
async def analyze_document(
    request: RatingRequest,
    current_user = Depends(get_current_active_user)
):
    """Analyze and rate a document"""
    try:
        result = await RatingService.analyze_document(
            request.document_id,
            str(current_user.id),
            request.force_refresh
        )
        
        from app.models.rating import DocumentRating
        rating = DocumentRating(**result["rating"])
        
        return RatingResponse(
            document_id=result["document_id"],
            rating=rating,
            document_summary=result["document_summary"],
            recommendations=result["recommendations"]
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to analyze document: {str(e)}"
        )

@router.get("/list")
async def get_document_ratings(
    current_user = Depends(get_current_active_user)
):
    """Get all document ratings for the user"""
    try:
        ratings = await RatingService.get_document_ratings(str(current_user.id))
        return {"ratings": ratings}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve ratings: {str(e)}"
        )

@router.delete("/{document_id}")
async def delete_document_rating(
    document_id: str,
    current_user = Depends(get_current_active_user)
):
    """Delete rating for a specific document"""
    try:
        success = await RatingService.delete_document_rating(
            document_id,
            str(current_user.id)
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Rating not found"
            )
        
        return {"message": "Rating deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete rating: {str(e)}"
        )
