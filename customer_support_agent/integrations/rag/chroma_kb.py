"""
Knowledge Base Service - RAG Integration with ChromaDB

Manages vector embeddings and semantic search over policy and support documents.
Uses ChromaDB for persistent vector storage and Chroma's embedding functions
(Google Gemini or local) for document indexing and retrieval.

FEATURES:
- Document ingestion: Index markdown and text files into vectors
- Semantic search: Find relevant documents using similarity matching
- Flexible embeddings: Support for Google Gemini or local embedding models
- Chunk-level indexing: Splits long documents into overlapping chunks for better retrieval

USAGE:
    from customer_support_agent.integrations.rag.chroma_kb import KnowledgeBaseService
    from customer_support_agent.core.settings import get_settings
    
    kb = KnowledgeBaseService(get_settings())
    
    # Index documents
    result = kb.ingest_directory(Path("docs/policies"))
    print(f"Indexed {result['chunks_indexed']} chunks from {result['files_indexed']} files")
    
    # Search knowledge base
    results = kb.search("What is coverage limit for collision?", top_k=3)
    for doc in results:
        print(f"Source: {doc['source']}, Distance: {doc['distance']}")
        print(f"Content: {doc['content'][:100]}...")
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any

import chromadb
from chromadb.utils import embedding_functions
from langchain_text_splitters import RecursiveCharacterTextSplitter

from customer_support_agent.core.settings import Settings


class KnowledgeBaseService:
    def __init__(self, settings: Settings):
        """
        Initialize Knowledge Base Service with ChromaDB client and embeddings.
        
        Args:
            settings (Settings): Application configuration with paths and API keys
        """
        self._settings = settings
        self._client = chromadb.PersistentClient(path=str(settings.chroma_rag_path))
        self._collection_name = "support_kb_gemini" if settings.google_api_key else "support_kb"
        self._embedding_function = self._build_embedding_function()
        self._collection = self._client.get_or_create_collection(
            name=self._collection_name,
            embedding_function=self._embedding_function,
        )
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.rag_chunk_size,
            chunk_overlap=settings.rag_chunk_overlap,
        )

    def _build_embedding_function(self) -> Any:
        """
        Select embedding function based on configuration.
        
        Uses Google Gemini embeddings if API key provided, otherwise uses Chroma's
        default local embeddings. Embeddings are used to convert text to vectors
        for semantic similarity search.
        
        Returns:
            Any: Chroma embedding function instance
            
        Raises:
            RuntimeError: If Google API key provided but initialization fails
        """
        if self._settings.google_api_key:
            # Chroma's GoogleGenaiEmbeddingFunction reads GOOGLE_API_KEY from env.
            os.environ.setdefault("GOOGLE_API_KEY", self._settings.google_api_key)
            try:
                return embedding_functions.GoogleGenaiEmbeddingFunction(
                    model_name=self._settings.effective_google_embedding_model,
                )
            except Exception as exc:
                raise RuntimeError(
                    "Gemini embedding initialization failed. Install `google-genai` and verify GOOGLE_API_KEY."
                ) from exc

        return embedding_functions.DefaultEmbeddingFunction()

    def ingest_directory(self, directory: Path, clear_existing: bool = False) -> dict[str, int]:
        """
        Index all markdown and text files from a directory into the vector database.
        
        Reads files, splits into chunks (with overlap for context), generates embeddings,
        and stores in ChromaDB collection. Documents are deduplicated by chunk content hash.
        
        Args:
            directory (Path): Directory containing .md and .txt files to index
            clear_existing (bool): If True, delete existing collection before indexing
            
        Returns:
            dict[str, int]: Statistics - files_indexed, chunks_indexed, collection_count
        """
        if clear_existing:
            self._client.delete_collection(name=self._collection_name)
            self._collection = self._client.get_or_create_collection(
                name=self._collection_name,
                embedding_function=self._embedding_function,
            )
        
        source_files = sorted(
            [
                *directory.glob("*.md"),
                *directory.glob("*.txt"),
            ]
        )

        docs: list[str] = []
        ids: list[str] = []
        metadatas: list[dict[str, Any]] = []

        for file_path in source_files:
            text = file_path.read_text(encoding="utf-8")
            chunks = self._splitter.split_text(text)

            for index, chunk in enumerate(chunks):
                chunk_hash = hashlib.sha1(chunk.encode("utf-8")).hexdigest()[:10]
                doc_id = f"{file_path.stem}-{index}-{chunk_hash}"
                docs.append(chunk)
                ids.append(doc_id)
                metadatas.append(
                    {
                        "source": file_path.name,
                        "chunk_index": index,
                    }
                )
            
        if docs:
            # upsert prevents duplicate-id failures when re-ingesting.
            self._collection.upsert(documents=docs, ids=ids, metadatas=metadatas)

        return {
            "files_indexed": len(source_files),
            "chunks_indexed": len(docs),
            "collection_count": self._collection.count(),
        }

    def search(self, query: str, top_k: int | None = None) -> list[dict[str, Any]]:
        """
        Search knowledge base for documents similar to query.
        
        Converts query to vector embedding and finds top-k most similar documents
        using cosine distance. Returns ranked results with source and relevance score.
        
        Args:
            query (str): Search query string (e.g., "What is collision coverage limit?")
            top_k (int, optional): Number of results to return (uses settings.rag_top_k if None)
            
        Returns:
            list[dict]: List of results with keys: content, source, distance
                        Empty list if collection is empty
        """
        if self._collection.count() == 0:
            return []
        
        results = self._collection.query(
            query_texts=[query],
            n_results=top_k or self._settings.rag_top_k,
            include=["documents", "metadatas", "distances"],
        )

        documents = (results.get("documents") or [[]])[0]
        metadatas = (results.get("metadatas") or [[]])[0]
        distances = (results.get("distances") or [[]])[0]

        combined: list[dict[str, Any]] = []
        for i, document in enumerate(documents):
            metadata = metadatas[i] if i < len(metadatas) else {}
            distance = distances[i] if i < len(distances) else None
            combined.append(
                {
                    "content": document,
                    "source": metadata.get("source", "unknown"),
                    "distance": distance,
                }
            )

        return combined
