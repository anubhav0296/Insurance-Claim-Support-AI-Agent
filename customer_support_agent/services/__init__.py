"""
Services Module - Business Logic Layer

This module contains the business logic layer of the application. Services orchestrate
repositories, integrations, and AI components to implement the core workflows.

TYPICAL SERVICE RESPONSIBILITIES:
1. Claim Processing: Accept claims from customers, validate, store, and initialize processing
2. Draft Generation: Retrieve context (memory, policies, tools) and generate AI recommendations
3. Draft Review & Approval: Handle agent decisions on auto-generated drafts
4. Memory Management: Store and retrieve customer history via LangMem
5. Knowledge Base: Ingest and manage insurance policy documents for RAG
6. RAG Retrieval: Query policy knowledge base for claim-relevant documents
7. LLM Integration: Call external LLMs (Groq, OpenAI, Google) for text generation

SERVICE STRUCTURE:
Services typically use this pattern:
    
    class MyService:
        def __init__(self, repositories, integrations):
            self.customer_repo = repositories.customers
            self.ticket_repo = repositories.tickets
            self.draft_repo = repositories.drafts
            self.llm = integrations.llm
            self.rag = integrations.rag
            self.memory = integrations.memory
        
        def process_claim(self, request):
            # 1. Validate input
            # 2. Get or create customer
            # 3. Create ticket
            # 4. Optionally generate draft
            # 5. Store in database
            # 6. Return result

INTEGRATION POINTS:
- Repositories: SQLite data access
- LLM: Groq/OpenAI/Google for text generation
- RAG: ChromaDB + embeddings for policy retrieval
- LangMem: Customer memory/history system
"""
