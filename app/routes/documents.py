from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status, Query, BackgroundTasks
from typing import Optional
from app.models.document import DocumentResponse, DocumentList
from app.services.document_service import DocumentService
from app.services.embedding_service import embedding_service
from app.services.vector_store_service import vector_store_service
from app.utils.auth_new import get_current_active_user
from app.core.exceptions import DocumentProcessingError, VectorStoreError
from bson import ObjectId
import asyncio

router = APIRouter()


async def process_document_background(document_id: str, user_id: str, user_email: str):
    """Background task to process document, create embeddings and add to vector store"""
    try:
        print(f"Background processing started for document {document_id} by user {user_email}")
        
        # Process document (extract text and chunk)
        processed_doc = await DocumentService.process_document(document_id)
        print(f"Document processing completed with status: {processed_doc.processing_status}")
        
        # If processing completed, create embeddings and add to vector store
        if processed_doc.processing_status == "completed":
            try:
                print("Starting embedding creation...")
                # Extract text again for chunking
                text = await DocumentService.extract_text(processed_doc.file_path, processed_doc.file_type)
                chunks = DocumentService.chunk_text(text)
                
                # Create embeddings
                chunks_data = await embedding_service.embed_document_chunks(chunks, document_id)
                
                # Add to vector store
                await vector_store_service.add_chunks(user_id, chunks_data)
                
                print(f"Background processing completed successfully for document {document_id}")
                
            except Exception as e:
                # Update document status to failed if embedding fails
                from app.core.database import get_database
                db = await get_database()
                await db.documents.update_one(
                    {"_id": ObjectId(document_id)},
                    {
                        "$set": {
                            "processing_status": "failed",
                            "processing_error": f"Embedding failed: {str(e)}",
                            "updated_at": processed_doc.updated_at
                        }
                    }
                )
                print(f"Background processing failed for document {document_id}: {str(e)}")
        
    except Exception as e:
        print(f"Background processing failed for document {document_id}: {str(e)}")
        # Update document status to failed
        try:
            from app.core.database import get_database
            db = await get_database()
            await db.documents.update_one(
                {"_id": ObjectId(document_id)},
                {
                    "$set": {
                        "processing_status": "failed",
                        "processing_error": str(e),
                        "updated_at": processed_doc.updated_at if 'processed_doc' in locals() else None
                    }
                }
            )
        except:
            pass


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    current_user = Depends(get_current_active_user)
):
    """Upload and queue document for background processing"""
    try:
        print(f"Starting document upload for user: {current_user.email}, file: {file.filename}")
        
        # Save file and create document record
        document = await DocumentService.save_uploaded_file(file, str(current_user.id))
        print(f"Document saved successfully with ID: {document.id}")
        
        # Add document processing to background tasks
        background_tasks.add_task(
            process_document_background, 
            str(document.id), 
            str(current_user.id),
            current_user.email
        )
        
        return DocumentResponse(
            id=str(document.id),
            filename=document.filename,
            original_filename=document.original_filename,
            file_size=document.file_size,
            file_type=document.file_type,
            processing_status=document.processing_status,
            content_summary=document.content_summary,
            chunk_count=document.chunk_count,
            created_at=document.created_at,
            updated_at=document.updated_at
        )
        
    except DocumentProcessingError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Upload failed: {str(e)}"
        )


@router.get("/", response_model=DocumentList)
async def get_documents(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    current_user = Depends(get_current_active_user)
):
    """Get user's documents with pagination"""
    try:
        result = await DocumentService.get_user_documents(
            str(current_user.id), 
            page=page, 
            per_page=per_page
        )
        
        documents = []
        for doc in result["documents"]:
            documents.append(DocumentResponse(
                id=str(doc.id),  # Use id property from DocumentInDB
                filename=doc.filename,
                original_filename=doc.original_filename,
                file_size=doc.file_size,
                file_type=doc.file_type,
                processing_status=doc.processing_status,
                content_summary=doc.content_summary,
                chunk_count=doc.chunk_count,
                created_at=doc.created_at,
                updated_at=doc.updated_at
            ))
        
        return DocumentList(
            documents=documents,
            total=result["total"],
            page=result["page"],
            per_page=result["per_page"]
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve documents: {str(e)}"
        )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    current_user = Depends(get_current_active_user)
):
    """Get specific document details"""
    try:
        document = await DocumentService.get_document(document_id, str(current_user.id))
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )
        
        return DocumentResponse(
            id=str(document.id),
            filename=document.filename,
            original_filename=document.original_filename,
            file_size=document.file_size,
            file_type=document.file_type,
            processing_status=document.processing_status,
            content_summary=document.content_summary,
            chunk_count=document.chunk_count,
            created_at=document.created_at,
            updated_at=document.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve document: {str(e)}"
        )


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    current_user = Depends(get_current_active_user)
):
    """Delete a document and its embeddings"""
    try:
        # Delete document from database
        success = await DocumentService.delete_document(document_id, str(current_user.id))
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )
        
        # Delete document chunks from vector store
        await vector_store_service.delete_document_chunks(str(current_user.id), document_id)
        
        return {"message": "Document deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete document: {str(e)}"
        )


@router.post("/{document_id}/reprocess")
async def reprocess_document(
    document_id: str,
    current_user = Depends(get_current_active_user)
):
    """Reprocess a document (extract text, chunk, and embed)"""
    try:
        # Verify document exists
        document = await DocumentService.get_document(document_id, str(current_user.id))
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )
        
        # Remove existing chunks from vector store
        await vector_store_service.delete_document_chunks(str(current_user.id), document_id)
        
        # Process document again
        processed_doc = await DocumentService.process_document(document_id)
        
        # If processing completed, create embeddings and add to vector store
        if processed_doc.processing_status == "completed":
            # Extract text for chunking
            text = await DocumentService.extract_text(processed_doc.file_path, processed_doc.file_type)
            chunks = DocumentService.chunk_text(text)
            
            # Create embeddings
            chunks_data = await embedding_service.embed_document_chunks(chunks, document_id)
            
            # Add to vector store
            await vector_store_service.add_chunks(str(current_user.id), chunks_data)
        
        return DocumentResponse(
            id=str(processed_doc.id),
            filename=processed_doc.filename,
            original_filename=processed_doc.original_filename,
            file_size=processed_doc.file_size,
            file_type=processed_doc.file_type,
            processing_status=processed_doc.processing_status,
            content_summary=processed_doc.content_summary,
            chunk_count=processed_doc.chunk_count,
            created_at=processed_doc.created_at,
            updated_at=processed_doc.updated_at
        )
        
    except HTTPException:
        raise
    except (DocumentProcessingError, VectorStoreError) as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reprocess document: {str(e)}"
        )


@router.get("/{document_id}/view")
async def view_document(
    document_id: str,
    current_user = Depends(get_current_active_user)
):
    """View document content in browser"""
    try:
        document = await DocumentService.get_document(document_id, str(current_user.id))
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )
        
        # Read file content
        import os
        from fastapi.responses import FileResponse
        
        if not os.path.exists(document.file_path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
        
        return FileResponse(
            document.file_path,
            filename=document.original_filename,
            media_type='application/octet-stream'
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to view document: {str(e)}"
        )
