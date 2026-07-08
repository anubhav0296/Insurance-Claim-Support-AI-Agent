"""
Customer Support Agent Package - Insurance Claim Support AI System

This is the main package for the Insurance Claim Support AI Agent. It orchestrates all components
needed to process insurance claims intelligently:

PACKAGE STRUCTURE:
- core/: Application configuration, settings management, and environment setup
- repositories/: Data access layer for SQLite database (customers, tickets, drafts)
- schemas/: Pydantic models for API request/response contracts and data validation
- services/: Business logic layer (claim processing, draft generation, memory management)
- integrations/: External LLM integrations (Groq, OpenAI, Google Gemini)
- api/: REST API endpoints for frontend communication

KEY WORKFLOWS:
1. Claim Registration: Customer submits a claim → stored as ticket
2. Draft Generation: AI retrieves context (memory, policies) → generates response recommendation
3. Draft Review: Agent approves/edits/discards draft
4. Customer Communication: Approved draft sent to customer
5. Memory Update: Interaction stored in LangMem for future context

The system uses three context sources:
- LangMem: Customer history and past interactions (long-term memory)
- RAG: Insurance policies and knowledge base (retrieval-augmented generation)
- Tools: Policy lookups, coverage calculations, external verifications
"""
