from datetime import datetime
from typing import List, Dict, Optional
from app.core.database import get_database
from app.models.chat import ChatCreate, ChatInDB, ChatSessionInDB, ChatMessage
from app.services.vector_store_service import vector_store_service
from app.services.llm_service import llm_service
from app.services.document_service import DocumentService
from app.utils.auth import generate_session_id
from app.core.exceptions import LLMError, VectorStoreError
from bson import ObjectId


class ChatService:
    @staticmethod
    async def create_chat_session(user_id: str, title: str = None) -> str:
        """Create a new chat session"""
        db = await get_database()
        
        session_id = generate_session_id()
        if not title:
            title = f"Chat {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        
        session_data = {
            "user_id": ObjectId(user_id),
            "session_id": session_id,
            "title": title,
            "message_count": 0,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        await db.chat_sessions.insert_one(session_data)
        return session_id
    
    @staticmethod
    async def get_chat_sessions(user_id: str, page: int = 1, per_page: int = 20) -> Dict:
        """Get user's chat sessions"""
        db = await get_database()
        
        skip = (page - 1) * per_page
        
        # Get sessions
        cursor = db.chat_sessions.find(
            {"user_id": ObjectId(user_id)}
        ).sort("updated_at", -1).skip(skip).limit(per_page)
        
        sessions = []
        async for session in cursor:
            # Convert ObjectId to string for ChatSessionInDB
            session["_id"] = str(session["_id"])
            session["user_id"] = str(session["user_id"])
            sessions.append(ChatSessionInDB(**session))
        
        # Get total count
        total = await db.chat_sessions.count_documents({"user_id": ObjectId(user_id)})
        
        return {
            "sessions": sessions,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page
        }
    
    @staticmethod
    async def get_chat_history(user_id: str, session_id: str) -> List[ChatMessage]:
        """Get chat history for a session"""
        print(f"Looking for session: {session_id} for user: {user_id}")
        db = await get_database()
        
        # Try to find session by session_id first (new format), then by _id (old format)
        session = await db.chat_sessions.find_one({
            "user_id": ObjectId(user_id),
            "session_id": session_id
        })
        
        # If not found by session_id, try by _id (for backward compatibility)
        if not session:
            try:
                session = await db.chat_sessions.find_one({
                    "user_id": ObjectId(user_id),
                    "_id": ObjectId(session_id)
                })
                if session:
                    print(f"Found session by ObjectId (old format): {session_id}")
            except:
                # If session_id is not a valid ObjectId, continue with session not found
                pass
        
        print(f"Session found: {session is not None}")
        
        if not session:
            # Let's check what sessions exist for this user
            existing_sessions = await db.chat_sessions.find({"user_id": ObjectId(user_id)}).to_list(None)
            print(f"Existing sessions for user: {[s.get('session_id') or str(s.get('_id')) for s in existing_sessions]}")
            raise ValueError("Chat session not found")
        
        # Get the actual session_id to use for querying messages
        actual_session_id = session.get("session_id") or str(session["_id"])
        
        # Get messages
        cursor = db.chats.find({
            "user_id": ObjectId(user_id),
            "session_id": actual_session_id
        }).sort("created_at", 1)
        
        messages = []
        async for chat in cursor:
            # Add user message
            messages.append(ChatMessage(
                role="user",
                content=chat["user_message"],
                timestamp=chat["created_at"]
            ))
            # Add assistant response
            messages.append(ChatMessage(
                role="assistant", 
                content=chat["assistant_response"],
                timestamp=chat["created_at"],
                metadata={"sources": chat.get("context_sources", [])}
            ))
        
        return messages
    
    @staticmethod
    async def send_message(user_id: str, chat_data: ChatCreate) -> Dict:
        """Send a message and get response"""
        db = await get_database()
        
        # Get or create session
        session_id = chat_data.session_id
        if not session_id:
            session_id = await ChatService.create_chat_session(user_id)
        else:
            # Verify session exists
            session = await db.chat_sessions.find_one({
                "user_id": ObjectId(user_id),
                "session_id": session_id
            })
            if not session:
                raise ValueError("Chat session not found")
        
        try:
            # Get chat history for context
            chat_history = await ChatService.get_chat_history(user_id, session_id)
            
            # Search for relevant documents
            search_results = await vector_store_service.search_similar(
                user_id=user_id,
                query=chat_data.message,
                top_k=5
            )
            
            # Extract context from search results
            context_texts = [result["text"] for result in search_results]
            
            # Generate LLM response
            response = await llm_service.generate_response(
                query=chat_data.message,
                context=context_texts,
                chat_history=[{"role": msg.role, "content": msg.content} for msg in chat_history]
            )
            
            # Prepare context sources
            context_sources = []
            for result in search_results:
                context_sources.append({
                    "text": result["text"][:200] + "..." if len(result["text"]) > 200 else result["text"],
                    "similarity_score": result["similarity_score"],
                    "document_id": result["document_id"],
                    "chunk_index": result["chunk_index"]
                })
            
            # Save chat message
            chat_doc = {
                "user_id": ObjectId(user_id),
                "session_id": session_id,
                "user_message": chat_data.message,
                "assistant_response": response,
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
            
            return {
                "session_id": session_id,
                "user_message": chat_data.message,
                "assistant_response": response,
                "context_sources": context_sources,
                "created_at": datetime.utcnow()
            }
            
        except (LLMError, VectorStoreError) as e:
            raise e
        except Exception as e:
            raise ValueError(f"Failed to process message: {str(e)}")
    
    @staticmethod
    async def delete_chat_session(user_id: str, session_id: str) -> bool:
        """Delete a chat session and all its messages"""
        db = await get_database()
        
        # Delete session
        session_result = await db.chat_sessions.delete_one({
            "user_id": ObjectId(user_id),
            "session_id": session_id
        })
        
        # Delete all messages in session
        messages_result = await db.chats.delete_many({
            "user_id": ObjectId(user_id),
            "session_id": session_id
        })
        
        return session_result.deleted_count > 0
    
    @staticmethod
    async def update_session_title(user_id: str, session_id: str, title: str) -> bool:
        """Update chat session title"""
        db = await get_database()
        
        result = await db.chat_sessions.update_one(
            {
                "user_id": ObjectId(user_id),
                "session_id": session_id
            },
            {
                "$set": {
                    "title": title,
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        return result.modified_count > 0
    
    @staticmethod
    async def get_chat_stats(user_id: str) -> Dict:
        """Get chat statistics for user"""
        db = await get_database()
        
        # Get session count
        session_count = await db.chat_sessions.count_documents({"user_id": ObjectId(user_id)})
        
        # Get message count
        message_count = await db.chats.count_documents({"user_id": ObjectId(user_id)})
        
        # Get document count
        document_count = await db.documents.count_documents({"user_id": ObjectId(user_id)})
        
        # Get vector store stats
        vector_stats = await vector_store_service.get_user_stats(user_id)
        
        return {
            "chat_sessions": session_count,
            "total_messages": message_count,
            "uploaded_documents": document_count,
            "indexed_chunks": vector_stats["total_chunks"]
        }
