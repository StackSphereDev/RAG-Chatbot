import os
import numpy as np
from typing import List, Optional
from app.core.config import settings
from app.core.exceptions import VectorStoreError
import pickle
import hashlib

# Try to import sentence-transformers, fall back to simple service
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    print("Warning: sentence-transformers not available, using simple embeddings")


class EmbeddingService:
    def __init__(self):
        self.model = None
        self.embedding_dim = None
        self.simple_service = None
        
        if SENTENCE_TRANSFORMERS_AVAILABLE:
            self._load_model()
        else:
            self._init_simple_service()
    
    def _load_model(self):
        """Load the sentence transformer model"""
        try:
            self.model = SentenceTransformer(settings.embedding_model)
            self.embedding_dim = self.model.get_sentence_embedding_dimension()
            print(f"Loaded embedding model: {settings.embedding_model}")
            print(f"Embedding dimension: {self.embedding_dim}")
        except Exception as e:
            print(f"Failed to load sentence-transformers: {str(e)}")
            self._init_simple_service()
    
    def _init_simple_service(self):
        """Initialize simple embedding service"""
        from .embedding_service_simple import SimpleEmbeddingService
        self.simple_service = SimpleEmbeddingService()
        self.embedding_dim = self.simple_service.get_embedding_dimension()
        print(f"Using simple embedding service with dimension: {self.embedding_dim}")
    
    def embed_text(self, text: str) -> List[float]:
        """Embed a single text"""
        if SENTENCE_TRANSFORMERS_AVAILABLE and self.model:
            try:
                embedding = self.model.encode(text, convert_to_numpy=True)
                return embedding.tolist()
            except Exception as e:
                print(f"Failed to embed with sentence-transformers: {str(e)}")
                if self.simple_service:
                    return self.simple_service.embed_text(text)
                raise VectorStoreError(f"Failed to embed text: {str(e)}")
        else:
            if self.simple_service:
                return self.simple_service.embed_text(text)
            raise VectorStoreError("No embedding service available")
    
    def embed_texts(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        """Embed multiple texts in batches"""
        if SENTENCE_TRANSFORMERS_AVAILABLE and self.model:
            try:
                embeddings = []
                for i in range(0, len(texts), batch_size):
                    batch_texts = texts[i:i + batch_size]
                    batch_embeddings = self.model.encode(
                        batch_texts, 
                        convert_to_numpy=True,
                        show_progress_bar=False
                    )
                    embeddings.extend(batch_embeddings.tolist())
                return embeddings
            except Exception as e:
                print(f"Failed to embed texts with sentence-transformers: {str(e)}")
                if self.simple_service:
                    return self.simple_service.embed_texts(texts, batch_size)
                raise VectorStoreError(f"Failed to embed texts: {str(e)}")
        else:
            if self.simple_service:
                return self.simple_service.embed_texts(texts, batch_size)
            raise VectorStoreError("No embedding service available")
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings"""
        return self.embedding_dim
    
    def get_text_hash(self, text: str) -> str:
        """Generate hash for text to use as cache key"""
        return hashlib.md5(text.encode('utf-8')).hexdigest()
    
    async def embed_document_chunks(self, chunks: List[str], document_id: str) -> List[dict]:
        """Embed document chunks and return chunk data with embeddings"""
        try:
            # Generate embeddings
            embeddings = self.embed_texts(chunks)
            
            # Create chunk data
            chunk_data = []
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                chunk_data.append({
                    "chunk_index": i,
                    "text": chunk,
                    "embedding": embedding,
                    "document_id": document_id,
                    "text_hash": self.get_text_hash(chunk)
                })
            
            return chunk_data
            
        except Exception as e:
            raise VectorStoreError(f"Failed to embed document chunks: {str(e)}")


# Global embedding service instance
embedding_service = EmbeddingService()
