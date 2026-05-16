from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from typing import Optional
from app.models.chat import ChatCreate, ChatResponse, ChatSessionList, ChatMessage
from app.services.chat_service import ChatService
from app.services.llm_service import llm_service
from app.services.vector_store_service import vector_store_service
from app.utils.auth_new import get_current_active_user
from app.core.exceptions import LLMError, VectorStoreError
import json

router = APIRouter()


@router.post("/", response_model=ChatResponse)
async def send_message(
    chat_data: ChatCreate,
    current_user = Depends(get_current_active_user)
):
    """Send a message and get AI response"""
    try:
        result = await ChatService.send_message(str(current_user.id), chat_data)
        
        return ChatResponse(
            id=str(result.get("id", "")),
            session_id=result["session_id"],
            user_message=result["user_message"],
            assistant_response=result["assistant_response"],
            context_sources=result["context_sources"],
            created_at=result["created_at"]
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except (LLMError, VectorStoreError) as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process message: {str(e)}"
        )


@router.post("/stream")
async def send_message_stream(
    chat_data: ChatCreate,
    current_user = Depends(get_current_active_user)
):
    """Send a message and get streaming AI response"""
    try:
        print(f"Starting chat stream for user: {current_user.email}, message: {chat_data.message[:50]}...")
        
        # Get or create session
        session_id = chat_data.session_id
        if not session_id:
            session_id = await ChatService.create_chat_session(str(current_user.id))
        
        # Get chat history for context
        chat_history = await ChatService.get_chat_history(str(current_user.id), session_id)
        
        # Search for relevant documents
        print("Searching for relevant documents...")
        if chat_data.document_id:
            print(f"Searching only in document: {chat_data.document_id}")
            search_results = await vector_store_service.search_similar(
                user_id=str(current_user.id),
                query=chat_data.message,
                top_k=5,
                document_id=chat_data.document_id
            )
        else:
            print("Searching in all documents")
            search_results = await vector_store_service.search_similar(
                user_id=str(current_user.id),
                query=chat_data.message,
                top_k=5
            )
        print(f"Found {len(search_results)} relevant documents")
        
        # Extract context from search results
        context_texts = [result["text"] for result in search_results]
        
        async def generate():
            try:
                print("Starting LLM streaming response...")
                # Generate streaming response
                full_response = ""
                async for chunk in llm_service.generate_streaming_response(
                    query=chat_data.message,
                    context=context_texts,
                    chat_history=[{"role": msg.role, "content": msg.content} for msg in chat_history]
                ):
                    full_response += chunk
                    yield f"data: {json.dumps({'chunk': chunk})}\n\n"
                
                print(f"LLM streaming completed, total response length: {len(full_response)}")
                
                # Prepare context sources
                context_sources = []
                for result in search_results:
                    context_sources.append({
                        "text": result["text"][:200] + "..." if len(result["text"]) > 200 else result["text"],
                        "similarity_score": result["similarity_score"],
                        "document_id": result["document_id"],
                        "chunk_index": result["chunk_index"]
                    })
                
                # Save complete chat message
                from app.core.database import get_database
                from datetime import datetime
                from bson import ObjectId
                
                db = await get_database()
                
                chat_doc = {
                    "user_id": ObjectId(current_user.id),
                    "session_id": session_id,
                    "user_message": chat_data.message,
                    "assistant_response": full_response,
                    "context_sources": context_sources,
                    "created_at": datetime.utcnow()
                }
                
                await db.chats.insert_one(chat_doc)
                
                # Update session
                await db.chat_sessions.update_one(
                    {"session_id": session_id},
                    {
                        "$inc": {"message_count": 1},
                        "$set": {"updated_at": datetime.utcnow()}
                    }
                )
                
                # Send final message with complete data
                yield f"data: {json.dumps({'done': True, 'session_id': session_id, 'sources': context_sources})}\n\n"
                
            except Exception as e:
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
        
        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "*",
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start streaming: {str(e)}"
        )


@router.get("/sessions", response_model=ChatSessionList)
async def get_chat_sessions(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    current_user = Depends(get_current_active_user)
):
    """Get user's chat sessions"""
    try:
        result = await ChatService.get_chat_sessions(
            str(current_user.id),
            page=page,
            per_page=per_page
        )
        
        sessions = []
        for session in result["sessions"]:
            # Access the session object directly to get all fields
            session_dict = {
                "id": str(session.id),  # MongoDB ObjectId as string
                "session_id": getattr(session, 'session_id', None),  # UUID from the database, with fallback
                "title": session.title,
                "message_count": session.message_count,
                "created_at": session.created_at.isoformat(),
                "updated_at": session.updated_at.isoformat(),
                "user_id": str(session.user_id)
            }
            
            # If no session_id exists, this is an old session - use the id as fallback
            if not session_dict["session_id"]:
                session_dict["session_id"] = session_dict["id"]
                print(f"Old session detected, using id as session_id: {session_dict['id']}")
            
            sessions.append(session_dict)
            print(f"Session dict from model: {session_dict}")  # Debug logging
        
        return ChatSessionList(
            sessions=sessions,
            total=result["total"],
            page=result["page"],
            per_page=result["per_page"]
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve chat sessions: {str(e)}"
        )


@router.get("/sessions/{session_id}/history")
async def get_chat_history(
    session_id: str,
    current_user = Depends(get_current_active_user)
):
    """Get chat history for a specific session"""
    try:
        messages = await ChatService.get_chat_history(str(current_user.id), session_id)
        
        return {
            "session_id": session_id,
            "messages": [
                {
                    "role": msg.role,
                    "content": msg.content,
                    "timestamp": msg.timestamp,
                    "metadata": msg.metadata
                }
                for msg in messages
            ]
        }
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve chat history: {str(e)}"
        )


@router.delete("/sessions/{session_id}")
async def delete_chat_session(
    session_id: str,
    current_user = Depends(get_current_active_user)
):
    """Delete a chat session and all its messages"""
    try:
        success = await ChatService.delete_chat_session(str(current_user.id), session_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found"
            )
        
        return {"message": "Chat session deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete chat session: {str(e)}"
        )


@router.put("/sessions/{session_id}/title")
async def update_session_title(
    session_id: str,
    title_data: dict,
    current_user = Depends(get_current_active_user)
):
    """Update chat session title"""
    try:
        title = title_data.get("title", "")
        if not title:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Title cannot be empty"
            )
        
        success = await ChatService.update_session_title(str(current_user.id), session_id, title)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found"
            )
        
        return {"message": "Session title updated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update session title: {str(e)}"
        )


@router.get("/stats")
async def get_chat_stats(current_user = Depends(get_current_active_user)):
    """Get chat and document statistics"""
    try:
        stats = await ChatService.get_chat_stats(str(current_user.id))
        return stats
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve stats: {str(e)}"
        )
