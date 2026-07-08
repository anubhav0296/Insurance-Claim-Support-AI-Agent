"""
Memory Module - Long-term Customer Context Management

Provides persistent storage and retrieval of customer interaction history.
Enables the agent to remember past conversations, claim patterns, and customer
preferences across multiple support sessions.

FEATURES:
- Persistent storage of customer interactions
- Semantic search over conversation history
- Context retrieval for personalized responses
- (Module implementation in progress)

INTENDED USAGE:
- Store customer support interactions in long-term memory
- Retrieve relevant past conversations when handling new claims
- Build customer context for more personalized support

INTEGRATION POINTS:
- Works with ChromaDB for vector storage
- Uses same embedding models as RAG module (Google Gemini or local)
- Accessed by services during draft generation for context enrichment

NOTE: This module structure is being developed. Check KnowledgeBaseService
      in rag/chroma_kb.py for similar patterns using ChromaDB.
"""

from customer_support_agent.integrations.memory.langmem_store import CustomerMemoryStore

__all__ = ["CustomerMemoryStore"]