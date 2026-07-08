"""
RAG Module - Retrieval-Augmented Generation with ChromaDB

Provides vector search capabilities over insurance policy and support documents.
Enables semantic retrieval of relevant documents to augment LLM responses with
accurate policy information.

COMPONENTS:

KnowledgeBaseService:
  - Manages ChromaDB collection for document storage
  - Handles document ingestion (chunks, embeds, stores)
  - Performs semantic search using query embeddings
  - Supports both Google Gemini and local embeddings

EMBEDDING OPTIONS:
  - Google Gemini Embeddings: Cloud-based, high quality (if GOOGLE_API_KEY provided)
  - Local Embeddings: Self-hosted Chroma default embeddings (offline, no API key)

WORKFLOW:

1. Initialization:
   kb = KnowledgeBaseService(settings)
   
2. Document Ingestion:
   result = kb.ingest_directory(Path("docs/policies"))
   -> Reads .md and .txt files
   -> Splits into overlapping chunks
   -> Generates embeddings
   -> Stores in ChromaDB

3. Search:
   results = kb.search("coverage limit for collision", top_k=3)
   -> Query converted to embedding
   -> Cosine similarity search
   -> Returns top-k most relevant documents

USAGE IN DRAFT GENERATION:
   LLM can retrieve policy documents during draft generation to ensure
   responses are factually accurate and policy-compliant. Search results
   are included in draft context for agent review.

DATA DIRECTORY:
   Requires docs/policies/ and docs/guides/ directories with markdown files.
   Run kb.ingest_directory() to index documents before search.
"""
