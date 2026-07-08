"""
Schemas Module - Data Models for API Contracts and Validation

This module defines all Pydantic models for API request/response contracts. These schemas ensure
type safety, automatic validation, and consistent data serialization across the application.
Schemas are organized into logical sections matching the claim processing workflow.

KEY SECTIONS:
1. CUSTOMER SIDE: Claim registration and submission (TicketCreateRequest)
2. AGENT SIDE: Claim display and management (TicketResponse)
3. CONTEXT TRACKING: Metadata about AI draft generation (DraftSignals, DraftHighlights)
4. COVERAGE RECOMMENDATION: AI-generated draft and context (DraftResponse, StructuredDraftContext)
5. DRAFT ACTIONS: Agent interactions with drafts (DraftUpdateRequest)
6. API RESPONSES: Unified response schemas (GenerateDraftResponse)
7. KNOWLEDGE BASE: Policy document ingestion (KnowledgeIngestRequest/Response)
8. MEMORY SYSTEM: Customer history retrieval (CustomerMemoriesResponse, CustomerMemorySearchResponse)

Each schema includes comprehensive docstrings explaining its purpose, usage, and field meanings.
"""

from customer_support_agent.schemas.api import (
    CustomerMemoriesResponse,
    CustomerMemorySearchResponse,
    DraftHighlights,
    DraftResponse,
    DraftSignals,
    DraftToolCall,
    DraftUpdateRequest,
    GenerateDraftResponse,
    KnowledgeIngestRequest,
    KnowledgeIngestResponse,
    StructuredDraftContext,
    TicketCreateRequest,
    TicketResponse,
)


__all__ = [
    "TicketCreateRequest",
    "TicketResponse",
    "DraftSignals",
    "DraftHighlights",
    "DraftToolCall",
    "StructuredDraftContext",
    "DraftResponse",
    "DraftUpdateRequest",
    "GenerateDraftResponse",
    "KnowledgeIngestRequest",
    "KnowledgeIngestResponse",
    "CustomerMemoriesResponse",
    "CustomerMemorySearchResponse",
]
