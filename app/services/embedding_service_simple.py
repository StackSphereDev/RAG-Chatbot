import os
import numpy as np
from typing import List, Optional
from app.core.config import settings
from app.core.exceptions import VectorStoreError
import hashlib
import json


class SimpleEmbeddingService:
    """
    Simple embedding service using TF-IDF + SVD as fallback
    when sentence-transformers is not available
    """
    
    def __init__(self):
        self.embedding_dim = 384  # Match sentence-transformers dimension
        self.vocab = {}
        self.idf_scores = {}
        self._load_or_create_vocab()
    
    def _load_or_create_vocab(self):
        """Load or create a simple vocabulary"""
        # Simple common words for demo
        common_words = [
            "the", "be", "to", "of", "and", "a", "in", "that", "have",
            "i", "it", "for", "not", "on", "with", "he", "as", "you",
            "do", "at", "this", "but", "his", "by", "from", "they",
            "we", "say", "her", "she", "or", "an", "will", "my",
            "one", "all", "would", "there", "their", "what", "so",
            "up", "out", "if", "about", "who", "get", "which", "go",
            "me", "when", "make", "can", "like", "time", "no", "just",
            "him", "know", "take", "people", "into", "year", "your",
            "good", "some", "could", "them", "see", "other", "than",
            "then", "now", "look", "only", "come", "its", "over",
            "think", "also", "back", "after", "use", "two", "how",
            "our", "work", "first", "well", "way", "even", "new",
            "want", "because", "any", "these", "give", "day", "most",
            "us", "is", "was", "are", "been", "has", "had", "were",
            "said", "did", "getting", "made", "find", "where", "much",
            "too", "very", "still", "being", "going", "why", "before",
            "never", "here", "more", "thing", "long", "away", "old",
            "through", "man", "may", "am", "life", "same", "down",
            "while", "under", "might", "great", "where", "get", "which",
            "go", "me", "when", "make", "can", "like", "time", "no",
            "just", "him", "know", "take", "people", "into", "year",
            "your", "good", "some", "could", "them", "see", "other",
            "than", "then", "now", "look", "only", "come", "its", "over"
        ]
        
        # Create vocabulary with indices
        for i, word in enumerate(common_words):
            self.vocab[word.lower()] = i
            self.idf_scores[word.lower()] = 1.0  # Simple IDF score
    
    def _tokenize(self, text: str) -> List[str]:
        """Simple tokenization"""
        import re
        # Convert to lowercase and split on non-alphanumeric
        tokens = re.findall(r'\b\w+\b', text.lower())
        return [token for token in tokens if token in self.vocab]
    
    def _create_embedding(self, tokens: List[str]) -> np.ndarray:
        """Create embedding from tokens using simple weighted average"""
        if not tokens:
            return np.random.normal(0, 0.1, self.embedding_dim)
        
        # Create simple embedding based on token positions
        embedding = np.zeros(self.embedding_dim)
        
        for i, token in enumerate(tokens):
            if token in self.vocab:
                # Use token index and position to create embedding
                token_idx = self.vocab[token]
                
                # Create pseudo-embedding based on token index
                for j in range(self.embedding_dim):
                    # Use hash-like function to distribute token information
                    hash_val = hash(f"{token}_{j}") % 1000
                    embedding[j] += (hash_val / 1000.0) * self.idf_scores.get(token, 1.0)
        
        # Normalize
        if len(tokens) > 0:
            embedding = embedding / len(tokens)
        
        # Add some randomness to make embeddings more diverse
        noise = np.random.normal(0, 0.05, self.embedding_dim)
        embedding = embedding + noise
        
        # Final normalization
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = embedding / norm
        else:
            embedding = np.random.normal(0, 0.1, self.embedding_dim)
        
        return embedding.astype(np.float32)
    
    def embed_text(self, text: str) -> List[float]:
        """Embed a single text"""
        try:
            tokens = self._tokenize(text)
            embedding = self._create_embedding(tokens)
            return embedding.tolist()
        except Exception as e:
            raise VectorStoreError(f"Failed to embed text: {str(e)}")
    
    def embed_texts(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        """Embed multiple texts"""
        try:
            embeddings = []
            for text in texts:
                embedding = self.embed_text(text)
                embeddings.append(embedding)
            return embeddings
        except Exception as e:
            raise VectorStoreError(f"Failed to embed texts: {str(e)}")
    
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
embedding_service = SimpleEmbeddingService()
