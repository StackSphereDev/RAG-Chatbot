import os
from typing import Optional, List
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Application
    app_name: str = "RAG Chatbot SaaS"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # Security
    secret_key: str = "your-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # Database
    mongodb_url: str = "mongodb://localhost:27017"
    database_name: str = "rag_chatbot"
    
    # File Upload
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    allowed_extensions: str = ".pdf,.txt"  # Store as string, convert to list in getter
    upload_dir: str = "uploads"
    
    # Vector Store
    vector_store_dir: str = "vector_store"
    embedding_model: str = "all-MiniLM-L6-v2"
    
    # LLM (Ollama)
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "mistral"
    
    # RAG Configuration
    chunk_size: int = 400
    chunk_overlap: int = 50
    top_k_retrieval: int = 5
    max_chat_history: int = 10
    
    @property
    def allowed_extensions_list(self) -> List[str]:
        """Get allowed extensions as a list"""
        if isinstance(self.allowed_extensions, str):
            return [ext.strip() for ext in self.allowed_extensions.split(',')]
        return self.allowed_extensions

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
