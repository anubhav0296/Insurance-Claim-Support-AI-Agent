from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application Settings Configuration Class
    
    Manages all environment variables and application configuration using Pydantic.
    Loads configuration from .env file and environment variables with type validation.
    Uses LRU caching to ensure a single Settings instance throughout the application.
    
    ATTRIBUTES - LLM CONFIGURATION:
        app_name (str): Display name of the application
        groq_api_key (str): API key for Groq LLM service
        groq_model (str): Groq model ID to use (default: llama-3.1-8b-instant)
        llm_temperature (float): Temperature for LLM responses (0.0=deterministic, 1.0=creative)
        openai_api_key (str): OpenAI API key (for future use)
        google_api_key (str): Google API key for embeddings
        google_embedding_model (str): Google Gemini embedding model ID
        enable_local_embeddings (bool): Use local embeddings instead of API-based
    
    ATTRIBUTES - STORAGE PATHS:
        workspace_dir (Path): Project root directory
        data_dir (Path): Directory for SQLite database
        db_path (Path): Path to SQLite database file
        chroma_rag_dir (Path): ChromaDB directory for policy/knowledge RAG
        chroma_mem0_dir (Path): ChromaDB directory for customer memory storage
        knowledge_base_dir (Path): Directory containing policy documents
    
    ATTRIBUTES - RAG & MEMORY CONFIGURATION:
        rag_chunk_size (int): Number of characters per document chunk for RAG (default: 800)
        rag_chunk_overlap (int): Overlap between chunks for context continuity (default: 120)
        rag_top_k (int): Number of policy documents to retrieve per query (default: 4)
        mem0_top_k (int): Number of customer memories to retrieve per query (default: 5)
    
    ATTRIBUTES - API CONFIGURATION:
        api_host (str): FastAPI server bind address (default: 0.0.0.0)
        api_port (int): FastAPI server port (default: 8000)
        dashboard_api_url (str): Dashboard frontend API URL for links
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "AI Copilot for Support Agents"

    groq_api_key: str = ""
    groq_model: str = "llama-3.1-8b-instant"
    llm_temperature: float = 0.2


    openai_api_key: str = ""
    google_api_key: str = ""
    google_embedding_model: str = "gemini-embedding-001"
    enable_local_embeddings: bool = False

    workspace_dir: Path = Path(__file__).resolve().parents[2]
    data_dir: Path = Path("data")
    db_path: Path = Path("data/support.db")
    chroma_rag_dir: Path = Path("data/chroma_rag")
    chroma_mem0_dir: Path = Path("data/chroma_mem0")
    knowledge_base_dir: Path = Path("knowledge_base")

    rag_chunk_size: int = 800
    rag_chunk_overlap: int = 120
    rag_top_k: int = 4
    mem0_top_k: int = 5

    api_host: str = "0.0.0.0"
    api_port: int = 8000

    dashboard_api_url: str = "http://localhost:8000"

    def resolve(self, path: Path) -> Path:
        """
        Resolve a potentially relative path to an absolute path.
        
        If the path is already absolute, return it as-is. If relative, resolve it
        against the project workspace root directory. This ensures consistent path
        handling regardless of the working directory.
        
        Args:
            path (Path): A pathlib.Path object that may be relative or absolute
            
        Returns:
            Path: An absolute path resolved against workspace_dir if needed
        """
        return path if path.is_absolute() else self.workspace_dir / path

    @property
    def db_file(self) -> Path:
        """
        Get the absolute path to the SQLite database file.
        
        Resolves the configured db_path against the project workspace, ensuring
        the path is absolute regardless of where the application is run from.
        This is used for all SQLite operations in the repositories layer.
        
        Returns:
            Path: Absolute path to the support.db database file
        """
        return self.resolve(self.db_path)

    @property
    def chroma_rag_path(self) -> Path:
        """
        Get the absolute path to the ChromaDB directory for RAG (policy knowledge base).
        
        This directory stores the vector embeddings and metadata for insurance policies,
        coverage guides, and rules. Used by RAG retrieval to find relevant documents
        when generating claim recommendations.
        
        Returns:
            Path: Absolute path to the chroma_rag directory
        """
        return self.resolve(self.chroma_rag_dir)

    @property
    def chroma_mem0_path(self) -> Path:
        """
        Get the absolute path to the ChromaDB directory for customer memory storage.
        
        This directory stores customer interaction history, past claims, preferences,
        and other contextual information. Used by LangMem to retrieve relevant
        customer memories when generating recommendations.
        
        Returns:
            Path: Absolute path to the chroma_mem0 directory
        """
        return self.resolve(self.chroma_mem0_dir)

    @property
    def knowledge_base_path(self) -> Path:
        """
        Get the absolute path to the knowledge base directory.
        
        This directory contains policy documents, coverage guides, and other
        source materials that are ingested into the RAG system. Files in this
        directory are processed and indexed when populating the chroma_rag store.
        
        Returns:
            Path: Absolute path to the knowledge_base directory
        """
        return self.resolve(self.knowledge_base_dir)

    @property
    def effective_google_embedding_model(self) -> str:
        """
        Get the effective Google embedding model name with automatic deprecated model upgrade.
        
        Google Gemini embedding API has deprecated several older model versions. This property
        automatically maps deprecated model IDs to the current supported version (gemini-embedding-001)
        to prevent API failures. It handles various input formats:
        - Models prefixed with "models/" (API format) are normalized
        - Deprecated aliases are automatically upgraded to the latest version
        - Unknown models are returned as-is (assume they're valid)
        
        Deprecated models that are auto-upgraded:
        - text-embedding-004
        - embedding-001
        - embedding-gecko-001
        - gemini-embedding-exp
        - gemini-embedding-exp-03-07
        
        Returns:
            str: A valid, currently supported Google embedding model ID
        """
        model = (self.google_embedding_model or "").strip()
        if not model:
            return "gemini-embedding-001"

        if model.startswith("models/"):
            model = model[len("models/") :]

        deprecated_aliases = {
            "text-embedding-004",
            "embedding-001",
            "embedding-gecko-001",
            "gemini-embedding-exp",
            "gemini-embedding-exp-03-07",
        }
        if model in deprecated_aliases:
            return "gemini-embedding-001"

        return model

@lru_cache
def get_settings() -> Settings:
    """
    Get the singleton Settings instance (cached for performance).
    
    Uses Python's functools.lru_cache decorator to ensure only one Settings
    object is created throughout the application lifecycle. This caching prevents
    repeated environment variable parsing and ensures all modules use the same
    configuration instance.
    
    Returns:
        Settings: The singleton Settings configuration object
    """
    return Settings()


def ensure_directories(settings: Settings | None = None) -> None:
    """
    Create all required directories for the application if they don't exist.
    
    Initializes the directory structure needed for:
    - SQLite database (data/)
    - RAG vector store (data/chroma_rag)
    - Customer memory store (data/chroma_mem0)
    - Knowledge base documents (knowledge_base/)
    
    Uses Path.mkdir(parents=True, exist_ok=True) to safely create nested directories
    without errors if they already exist. Should be called once at application startup.
    
    Args:
        settings (Settings | None): Configuration object. If None, uses get_settings() 
                                   to retrieve the singleton instance.
    """
    config = settings or get_settings()

    for path in (
        config.resolve(config.data_dir),
        config.chroma_rag_path,
        config.chroma_mem0_path,
        config.knowledge_base_path,
    ):
        path.mkdir(parents=True, exist_ok=True)
