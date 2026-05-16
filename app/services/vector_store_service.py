import os
import pickle
import numpy as np
import faiss
from typing import List, Dict, Tuple, Optional
from app.core.config import settings
from app.core.exceptions import VectorStoreError
from app.services.embedding_service import embedding_service
from bson import ObjectId


class VectorStoreService:
    def __init__(self):
        self.index_dir = settings.vector_store_dir
        self.index = None
        self.chunk_metadata = []
        self.user_index_path = None
        self._ensure_index_dir()
    
    def _ensure_index_dir(self):
        """Ensure vector store directory exists"""
        os.makedirs(self.index_dir, exist_ok=True)
    
    def _get_user_index_path(self, user_id: str) -> str:
        """Get path for user's vector index"""
        return os.path.join(self.index_dir, f"user_{user_id}_index.faiss")
    
    def _get_user_metadata_path(self, user_id: str) -> str:
        """Get path for user's metadata file"""
        return os.path.join(self.index_dir, f"user_{user_id}_metadata.pkl")
    
    async def create_user_index(self, user_id: str):
        """Create a new FAISS index for a user"""
        try:
            embedding_dim = embedding_service.get_embedding_dimension()
            
            # Create FAISS index (using Inner Product for cosine similarity)
            index = faiss.IndexFlatIP(embedding_dim)
            
            # Save index
            index_path = self._get_user_index_path(user_id)
            faiss.write_index(index, index_path)
            
            # Initialize empty metadata
            metadata_path = self._get_user_metadata_path(user_id)
            with open(metadata_path, 'wb') as f:
                pickle.dump([], f)
            
            print(f"Created vector index for user {user_id}")
            
        except Exception as e:
            raise VectorStoreError(f"Failed to create user index: {str(e)}")
    
    async def load_user_index(self, user_id: str) -> bool:
        """Load user's FAISS index and metadata"""
        try:
            index_path = self._get_user_index_path(user_id)
            metadata_path = self._get_user_metadata_path(user_id)
            
            if not os.path.exists(index_path) or not os.path.exists(metadata_path):
                await self.create_user_index(user_id)
            
            # Load index
            self.index = faiss.read_index(index_path)
            
            # Load metadata
            with open(metadata_path, 'rb') as f:
                self.chunk_metadata = pickle.load(f)
            
            self.user_index_path = user_id
            return True
            
        except Exception as e:
            raise VectorStoreError(f"Failed to load user index: {str(e)}")
    
    async def add_chunks(self, user_id: str, chunks_data: List[Dict]):
        """Add document chunks to vector store"""
        try:
            # Load user index if not already loaded
            if not self.index or self.user_index_path != user_id:
                await self.load_user_index(user_id)
            
            # Prepare embeddings
            embeddings = []
            metadata = []
            
            for chunk_data in chunks_data:
                embedding = np.array(chunk_data["embedding"], dtype=np.float32)
                # Normalize for cosine similarity
                embedding = embedding / np.linalg.norm(embedding)
                embeddings.append(embedding)
                
                metadata.append({
                    "chunk_index": chunk_data["chunk_index"],
                    "text": chunk_data["text"],
                    "document_id": chunk_data["document_id"],
                    "text_hash": chunk_data["text_hash"]
                })
            
            # Add to index
            embeddings_array = np.vstack(embeddings)
            self.index.add(embeddings_array)
            
            # Update metadata
            self.chunk_metadata.extend(metadata)
            
            # Save updated index and metadata
            await self._save_user_index(user_id)
            
            print(f"Added {len(chunks_data)} chunks to user {user_id} vector store")
            
        except Exception as e:
            raise VectorStoreError(f"Failed to add chunks to vector store: {str(e)}")
    
    async def _save_user_index(self, user_id: str):
        """Save user's index and metadata to disk"""
        try:
            index_path = self._get_user_index_path(user_id)
            metadata_path = self._get_user_metadata_path(user_id)
            
            # Save index
            faiss.write_index(self.index, index_path)
            
            # Save metadata
            with open(metadata_path, 'wb') as f:
                pickle.dump(self.chunk_metadata, f)
                
        except Exception as e:
            raise VectorStoreError(f"Failed to save user index: {str(e)}")
    
    async def search_similar(self, user_id: str, query: str, top_k: int = None, document_id: str = None) -> List[Dict]:
        """Search for similar chunks"""
        try:
            if top_k is None:
                top_k = settings.top_k_retrieval
            
            # Load user index if not already loaded
            if not self.index or self.user_index_path != user_id:
                await self.load_user_index(user_id)
            
            if self.index.ntotal == 0:
                return []
            
            # Embed query
            query_embedding = embedding_service.embed_text(query)
            query_embedding = np.array(query_embedding, dtype=np.float32)
            query_embedding = query_embedding / np.linalg.norm(query_embedding)
            
            # Search
            query_embedding = query_embedding.reshape(1, -1)
            scores, indices = self.index.search(query_embedding, min(top_k, self.index.ntotal))
            
            # Prepare results
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < len(self.chunk_metadata):
                    metadata = self.chunk_metadata[idx].copy()
                    metadata["similarity_score"] = float(score)
                    
                    # Filter by document_id if provided
                    if document_id and metadata.get("document_id") != document_id:
                        continue
                    
                    results.append(metadata)
            
            return results
            
        except Exception as e:
            raise VectorStoreError(f"Failed to search vector store: {str(e)}")
    
    async def delete_document_chunks(self, user_id: str, document_id: str):
        """Remove all chunks for a specific document"""
        try:
            # Load user index if not already loaded
            if not self.index or self.user_index_path != user_id:
                await self.load_user_index(user_id)
            
            # Filter out chunks for the document
            original_count = len(self.chunk_metadata)
            self.chunk_metadata = [
                chunk for chunk in self.chunk_metadata 
                if chunk["document_id"] != document_id
            ]
            
            removed_count = original_count - len(self.chunk_metadata)
            
            if removed_count > 0:
                # Rebuild index with remaining chunks
                await self._rebuild_index(user_id)
                print(f"Removed {removed_count} chunks for document {document_id}")
            
        except Exception as e:
            raise VectorStoreError(f"Failed to delete document chunks: {str(e)}")
    
    async def _rebuild_index(self, user_id: str):
        """Rebuild the entire index from metadata"""
        try:
            embedding_dim = embedding_service.get_embedding_dimension()
            
            # Create new index
            self.index = faiss.IndexFlatIP(embedding_dim)
            
            if self.chunk_metadata:
                # Re-embed all chunks and add to index
                texts = [chunk["text"] for chunk in self.chunk_metadata]
                embeddings = embedding_service.embed_texts(texts)
                
                embeddings_array = np.array(embeddings, dtype=np.float32)
                # Normalize for cosine similarity
                embeddings_array = embeddings_array / np.linalg.norm(embeddings_array, axis=1, keepdims=True)
                
                self.index.add(embeddings_array)
            
            # Save updated index
            await self._save_user_index(user_id)
            
        except Exception as e:
            raise VectorStoreError(f"Failed to rebuild index: {str(e)}")
    
    async def get_user_stats(self, user_id: str) -> Dict:
        """Get statistics for user's vector store"""
        try:
            # Load user index if not already loaded
            if not self.index or self.user_index_path != user_id:
                await self.load_user_index(user_id)
            
            return {
                "total_chunks": len(self.chunk_metadata),
                "index_size": self.index.ntotal,
                "embedding_dimension": embedding_service.get_embedding_dimension()
            }
            
        except Exception as e:
            raise VectorStoreError(f"Failed to get user stats: {str(e)}")


# Global vector store service instance
vector_store_service = VectorStoreService()
