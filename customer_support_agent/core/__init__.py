"""
Core Configuration Module - Application Settings and Initialization

This module manages all application-level configuration, environment variables, and directory setup.
It provides a centralized configuration object (Settings) that all other modules use to access
settings like API keys, model names, database paths, and RAG configuration.

KEY RESPONSIBILITIES:
1. Load and validate environment variables from .env file
2. Define default paths for database, knowledge base, and RAG/memory storage
3. Provide path resolution utilities for both absolute and relative paths
4. Ensure required directories exist before the application runs
5. Support multiple embedding models with auto-upgrade for deprecated versions

CONFIGURATION CATEGORIES:
- LLM Settings: Groq API key, model name, temperature (controls randomness)
- Embedding Settings: Google Gemini embedding model with deprecated alias handling
- Storage Paths: Database, ChromaDB (RAG), ChromaDB (Memory), knowledge base
- RAG Settings: Chunk size/overlap for document splitting, top-k retrieval count
- Memory Settings: LangMem top-k for similar memory retrieval
- API Settings: Host and port for FastAPI server
"""

from customer_support_agent.core.settings import Settings, ensure_directories, get_settings

__all__ = ["Settings", "get_settings", "ensure_directories"]