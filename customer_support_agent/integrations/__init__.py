"""
Integrations Module - External System and API Connectors

This module provides integrations with external systems and services that the
claim support agent needs to function. These integrations abstract away API details
and provide clean Python interfaces to external services.

SUBMODULES:

rag:
  - RAG (Retrieval-Augmented Generation) with ChromaDB
  - Vector search over policy and support documents
  - Semantic retrieval for augmenting LLM responses

memory:
  - Long-term memory systems for customer context
  - Persistent storage of customer interactions and history
  - (Module structure TBD)

tools:
  - LLM-callable support tools (customer plans, ticket load, etc.)
  - Utilities for LLM to query data during draft generation

EXTERNAL SERVICES INTEGRATED:
1. LLM Services: Language model APIs for text generation
   - Groq API: Fast open-source LLM (Llama 3.1)
   - OpenAI API: GPT models for higher quality responses
   - Google Gemini API: Text generation and embeddings

2. Embeddings: Vector embeddings for RAG and memory
   - Google Gemini Embeddings: Cloud-based vector generation
   - Local Embeddings: Self-hosted (offline, no API needed)

3. Vector Databases: Store and retrieve embeddings
   - ChromaDB: Persistent vector storage for policies (RAG) and history (memory)

4. Memory Systems: Long-term customer context
   - Mem0: Long-term memory system for customer interactions (future)
   - Custom Memory: In-memory or vector-based history

TYPICAL USAGE:
    from customer_support_agent.integrations.rag.chroma_kb import KnowledgeBaseService
    from customer_support_agent.integrations.tools import get_support_tools
    
    # Initialize RAG
    kb = KnowledgeBaseService(settings)
    kb.ingest_directory(Path("docs/policies"))
    policy_docs = kb.search("collision coverage limit", top_k=3)
    
    # Get tools for LLM
    tools = get_support_tools()

CONFIGURATION:
All integrations configured via environment variables:
- GROQ_API_KEY: Groq LLM API key
- GOOGLE_API_KEY: Google API key for embeddings and Gemini
- CHROMA_RAG_PATH: Path to ChromaDB RAG collection
"""
