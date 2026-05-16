import os
import uuid
from datetime import datetime
from typing import List, Optional
from fastapi import UploadFile
from app.core.database import get_database
from app.core.config import settings
from app.models.document import DocumentCreate, DocumentInDB, DocumentChunk
from app.core.exceptions import DocumentProcessingError
from bson import ObjectId
import pdfplumber
import re


class DocumentService:
    @staticmethod
    async def save_uploaded_file(file: UploadFile, user_id: str) -> DocumentInDB:
        """Save uploaded file and create document record"""
        
        # Validate file
        DocumentService._validate_file(file)
        
        # Generate unique filename
        file_extension = os.path.splitext(file.filename)[1].lower()
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(settings.upload_dir, unique_filename)
        
        # Save file to disk
        os.makedirs(settings.upload_dir, exist_ok=True)
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Create document record
        document_data = DocumentCreate(
            filename=unique_filename,
            original_filename=file.filename,
            file_size=len(content),
            file_type=file_extension,
            user_id=user_id  # Pass as string, PyObjectId will handle conversion
        )
        
        db = await get_database()
        
        doc_dict = document_data.dict()
        doc_dict.update({
            "file_path": file_path,
            "processing_status": "pending",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        })
        
        result = await db.documents.insert_one(doc_dict)
        
        # Get created document
        created_doc = await db.documents.find_one({"_id": result.inserted_id})
        
        # Convert ObjectId to string for DocumentInDB
        created_doc["_id"] = str(created_doc["_id"])
        created_doc["user_id"] = str(created_doc["user_id"])
        
        return DocumentInDB(**created_doc)
    
    @staticmethod
    def _validate_file(file: UploadFile):
        """Validate uploaded file"""
        if not file.filename:
            raise DocumentProcessingError("No filename provided")
        
        file_extension = os.path.splitext(file.filename)[1].lower()
        if file_extension not in settings.allowed_extensions_list:
            raise DocumentProcessingError(
                f"File type {file_extension} not allowed. "
                f"Allowed types: {', '.join(settings.allowed_extensions_list)}"
            )
        
        if file.size and file.size > settings.max_file_size:
            raise DocumentProcessingError(
                f"File size exceeds maximum allowed size of {settings.max_file_size / (1024*1024):.1f}MB"
            )
    
    @staticmethod
    async def extract_text_from_pdf(file_path: str) -> str:
        """Extract text from PDF file"""
        try:
            text = ""
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            
            return text.strip()
        except Exception as e:
            raise DocumentProcessingError(f"Failed to extract text from PDF: {str(e)}")
    
    @staticmethod
    async def extract_text_from_txt(file_path: str) -> str:
        """Extract text from TXT file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except UnicodeDecodeError:
            # Try with different encoding
            try:
                with open(file_path, 'r', encoding='latin-1') as file:
                    return file.read()
            except Exception as e:
                raise DocumentProcessingError(f"Failed to read text file: {str(e)}")
        except Exception as e:
            raise DocumentProcessingError(f"Failed to read text file: {str(e)}")
    
    @staticmethod
    async def extract_text(file_path: str, file_type: str) -> str:
        """Extract text based on file type"""
        if file_type == ".pdf":
            return await DocumentService.extract_text_from_pdf(file_path)
        elif file_type == ".txt":
            return await DocumentService.extract_text_from_txt(file_path)
        else:
            raise DocumentProcessingError(f"Unsupported file type: {file_type}")
    
    @staticmethod
    def chunk_text(text: str, chunk_size: int = None, chunk_overlap: int = None) -> List[str]:
        """Split text into chunks with optimized algorithm"""
        if chunk_size is None:
            chunk_size = settings.chunk_size
        if chunk_overlap is None:
            chunk_overlap = settings.chunk_overlap
        
        # Clean text
        text = re.sub(r'\s+', ' ', text).strip()
        
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            if end >= len(text):
                chunks.append(text[start:].strip())
                break
            
            # Try to find a good breaking point (sentence or paragraph)
            chunk = text[start:end]
            
            # Look for sentence endings in the chunk
            sentence_endings = ['. ', '! ', '? ', '\n']
            best_break = -1
            
            # Search from the end backwards, but limit search to last 200 characters
            search_limit = min(200, len(chunk))
            for i in range(len(chunk) - 1, max(len(chunk) - search_limit - 1, -1), -1):
                for ending in sentence_endings:
                    if chunk[i:i+len(ending)] == ending:
                        best_break = i + len(ending)
                        break
                if best_break != -1:
                    break
            
            if best_break != -1:
                chunks.append(chunk[:best_break].strip())
                start = start + best_break - chunk_overlap
            else:
                # No good break point, just split at chunk_size
                chunks.append(chunk.strip())
                start = end - chunk_overlap
        
        return [chunk for chunk in chunks if chunk]
    
    @staticmethod
    async def process_document(document_id: str) -> DocumentInDB:
        """Process document: extract text, chunk, and update status"""
        print(f"Processing document ID: {document_id}")
        db = await get_database()
        
        # Get document
        document = await db.documents.find_one({"_id": ObjectId(document_id)})
        if not document:
            raise DocumentProcessingError("Document not found")
        
        try:
            print("Updating document status to 'processing'")
            # Update status to processing
            await db.documents.update_one(
                {"_id": ObjectId(document_id)},
                {"$set": {"processing_status": "processing", "updated_at": datetime.utcnow()}}
            )
            
            print(f"Extracting text from {document['file_path']} (type: {document['file_type']})")
            # Extract text
            text = await DocumentService.extract_text(document["file_path"], document["file_type"])
            print(f"Text extraction completed, length: {len(text)}")
            
            print("Creating text chunks")
            # Create chunks with progress tracking
            chunks = DocumentService.chunk_text(text)
            print(f"Created {len(chunks)} chunks from {len(text)} characters")
            
            # Update document with processing results
            content_summary = text[:200] + "..." if len(text) > 200 else text
            
            print("Updating document with processing results")
            await db.documents.update_one(
                {"_id": ObjectId(document_id)},
                {
                    "$set": {
                        "processing_status": "completed",
                        "content_summary": content_summary,
                        "chunk_count": len(chunks),
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            # Get updated document
            updated_doc = await db.documents.find_one({"_id": ObjectId(document_id)})
            
            if updated_doc:
                # Convert ObjectId to string for DocumentInDB
                updated_doc["_id"] = str(updated_doc["_id"])
                updated_doc["user_id"] = str(updated_doc["user_id"])
                print(f"Document processing completed successfully for ID: {document_id}")
                return DocumentInDB(**updated_doc)
            return None
            
        except Exception as e:
            print(f"Error processing document {document_id}: {str(e)}")
            # Update status to failed
            await db.documents.update_one(
                {"_id": ObjectId(document_id)},
                {
                    "$set": {
                        "processing_status": "failed",
                        "processing_error": str(e),
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            raise DocumentProcessingError(f"Document processing failed: {str(e)}")
    
    @staticmethod
    async def get_user_documents(user_id: str, page: int = 1, per_page: int = 20) -> dict:
        """Get user's documents with pagination"""
        db = await get_database()
        
        skip = (page - 1) * per_page
        
        # Get documents
        cursor = db.documents.find(
            {"user_id": ObjectId(user_id)}
        ).sort("created_at", -1).skip(skip).limit(per_page)
        
        documents = []
        async for doc in cursor:
            # Convert ObjectId to string for DocumentInDB
            doc["_id"] = str(doc["_id"])
            doc["user_id"] = str(doc["user_id"])
            documents.append(DocumentInDB(**doc))
        
        # Get total count
        total = await db.documents.count_documents({"user_id": ObjectId(user_id)})
        
        return {
            "documents": documents,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page
        }
    
    @staticmethod
    async def get_document(document_id: str, user_id: str) -> Optional[DocumentInDB]:
        """Get specific document"""
        db = await get_database()
        
        document = await db.documents.find_one({
            "_id": ObjectId(document_id),
            "user_id": ObjectId(user_id)
        })
        
        if document:
            # Convert ObjectId to string for DocumentInDB
            document["_id"] = str(document["_id"])
            document["user_id"] = str(document["user_id"])
            return DocumentInDB(**document)
        return None
    
    @staticmethod
    async def delete_document(document_id: str, user_id: str) -> bool:
        """Delete document and associated file"""
        db = await get_database()
        
        # Get document
        document = await db.documents.find_one({
            "_id": ObjectId(document_id),
            "user_id": ObjectId(user_id)
        })
        
        if not document:
            return False
        
        # Delete file from disk
        try:
            if os.path.exists(document["file_path"]):
                os.remove(document["file_path"])
        except Exception:
            pass  # Continue even if file deletion fails
        
        # Delete document from database
        result = await db.documents.delete_one({
            "_id": ObjectId(document_id),
            "user_id": ObjectId(user_id)
        })
        
        return result.deleted_count > 0
