"""
Insurance Claim Support Agent - API Request/Response Schemas

This module defines Pydantic models for API contracts between the frontend (customer/agent interface),
backend services, and LLM integration points. These schemas ensure data validation, type safety, and
consistent serialization/deserialization across the application.
"""

from __future__ import annotations
from typing import Any, Literal
from pydantic import BaseModel, EmailStr, Field


class TicketCreateRequest(BaseModel):
    """
    SECTION 1: CUSTOMER SIDE - Claim Registration Request Schema
    
    Validates incoming claim registration from customers. This data initiates the entire claim workflow
    and is stored as a ticket in the database. Each field is validated to ensure data quality before
    processing.
    
    Attributes:
        customer_email: Customer's email address (validated against RFC standards)
        customer_name: Customer's full name (optional, extracted from email if not provided)
        customer_company: Organization/company name (optional, for B2B claims)
        subject: Brief claim title/summary (minimum 3 characters for meaningful context)
        description: Detailed claim description (minimum 10 characters for sufficient context)
        priority: Urgency level of claim (low/medium/high/urgent, defaults to medium)
        auto_generate: Flag to automatically generate AI draft response upon claim creation
    """
    customer_email: EmailStr
    customer_name: str | None = None
    customer_company: str | None = None
    subject: str = Field(min_length=3)
    description: str = Field(min_length=10)
    priority: Literal["low", "medium", "high", "urgent"] = "medium"
    auto_generate: bool = True



class TicketResponse(BaseModel):
    """
    SECTION 2: AGENT SIDE - Claim Display Response Schema
    
    Returns complete claim information to the agent dashboard. This is used when displaying all claims
    in the claims list and when clicking on a specific claim for detailed review. Contains all metadata
    needed for the agent to understand the claim context.
    
    Attributes:
        id: Unique claim/ticket identifier in the system
        customer_id: Foreign key linking to the customer record
        customer_email: Email of the claim registrant (for contact purposes)
        customer_name: Customer's full name
        customer_company: Company affiliation if applicable
        subject: Claim title/summary
        description: Full claim description/narrative
        status: Current claim status (registered, assigned, in_progress, resolved, closed)
        priority: Urgency level inherited from creation request
        created_at: ISO-8601 timestamp of claim submission
        updated_at: ISO-8601 timestamp of last modification
    """
    id: int
    customer_id: int
    customer_email: EmailStr
    customer_name: str | None = None
    customer_company: str | None = None
    subject: str
    description: str
    status: str
    priority: str
    created_at: str
    updated_at: str


class DraftSignals(BaseModel):
    """
    CONTEXT TRACKING: Metrics for Automated Draft Generation
    
    Captures quantitative signals about which knowledge sources contributed to the AI draft.
    This metadata helps agents understand WHY the AI generated a specific response and increases
    transparency/trust. Used in coverage recommendation generation workflow.
    
    Attributes:
        memory_hit_count: Number of relevant customer memories retrieved from LangMem
        knowledge_hit_count: Number of policy documents/knowledge base chunks matched
        tool_call_count: Number of external tools (policy lookup, calculations, etc.) executed
        tool_error_count: Number of tool calls that failed (useful for debugging)
        knowledge_sources: List of specific knowledge document IDs that contributed to draft
    """
    memory_hit_count: int = 0
    knowledge_hit_count: int = 0
    tool_call_count: int = 0
    tool_error_count: int = 0
    knowledge_sources: list[str] = Field(default_factory=list)


class DraftHighlights(BaseModel):
    """
    CONTEXT DISPLAY: Key Excerpts Used in Draft Generation
    
    Contains human-readable excerpts from memory, knowledge base, and tool outputs that the LLM
    used to generate the automated draft. These highlights are displayed to agents showing "why"
    the system made specific recommendations, enabling informed decisions on approval/rejection.
    
    Attributes:
        memory: List of relevant past customer interactions/histories used
        knowledge: List of relevant policy clauses/rules cited
        tools: List of tool results (e.g., "Coverage verified: $50,000 limit applied")
    """
    memory: list[str] = Field(default_factory=list)
    knowledge: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)


class DraftToolCall(BaseModel):
    """
    CONTEXT DETAIL: Individual Tool Execution Record
    
    Records a single tool invocation (e.g., policy database lookup, claims calculator, coverage checker)
    executed during draft generation. Useful for debugging and explaining the AI's reasoning to agents.
    
    Attributes:
        tool_name: Name of the invoked tool (e.g., "policy_lookup", "coverage_calculator")
        tool_call_id: Unique ID for this tool call invocation (for tracing)
        arguments: Input parameters passed to the tool (dict format)
        status: Result status (success/failed/partial)
        summary: Brief description of what was attempted
        output: Structured tool response (parsed result)
        output_text: Human-readable tool output as text
    """
    tool_name: str
    tool_call_id: str | None = None
    arguments: dict[str, Any] = Field(default_factory=dict)
    status: str
    summary: str | None = None
    output: dict[str, Any] | None = None
    output_text: str


class StructuredDraftContext(BaseModel):
    """
    COVERAGE RECOMMENDATION: Complete AI Draft Generation Context
    
    Encapsulates all context used by the LLM to generate an automated coverage recommendation/draft.
    This is the "source of truth" for understanding how the AI arrived at its recommendation.
    Shown to agents when they review the auto-generated draft - they can see exactly what data
    was considered (customer history, policies, previous cases, tool results).
    
    Attributes:
        version: Schema version for backward compatibility (currently v2)
        ticket: The claim/ticket data being responded to
        customer: Customer profile and history
        signals: Quantitative metrics of knowledge sources used (memory hits, knowledge hits, etc.)
        highlights: Human-readable excerpts from each source type
        memory_hits: Retrieved similar past cases from customer memory (LangMem results)
        knowledge_hits: Retrieved relevant policy documents/rules from knowledge base (RAG results)
        tool_calls: Record of all external tool calls executed (policy lookups, calculations)
        errors: Any errors encountered during context assembly
    """
    version: int = 2
    ticket: dict[str, Any] | None = None
    customer: dict[str, Any] | None = None
    signals: DraftSignals | dict[str, Any] | None = None
    highlights: DraftHighlights | dict[str, Any] | None = None
    memory_hits: list[dict[str, Any]] = Field(default_factory=list)
    knowledge_hits: list[dict[str, Any]] = Field(default_factory=list)
    tool_calls: list[DraftToolCall | dict[str, Any]] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)



class DraftResponse(BaseModel):
    """
    COVERAGE RECOMMENDATION: AI-Generated Draft Response Schema
    
    Represents the automated draft (coverage recommendation) generated by the AI system when an agent
    clicks on a claim. The agent can then APPROVE (send to customer), REQUEST INFO (ask customer for
    clarification), or DISCARD (reject and write manually). This is the output of the recommendation
    generation workflow.
    
    Attributes:
        id: Unique identifier for this draft in the database
        ticket_id: Link to the claim/ticket this draft responds to
        content: The actual AI-generated response text (the recommendation itself)
        context_used: Complete context (memory, knowledge, tools) used to generate this draft
        starus: Current draft status (pending=awaiting approval, accepted=approved, discarded=rejected)
        created_at: When the draft was generated
    """
    id: int
    ticket_id: int
    content: str
    context_used: StructuredDraftContext | dict[str, Any] | None = None
    starus: str
    created_at: str


class DraftUpdateRequest(BaseModel):
    """
    DRAFT ACTION: Agent's Response to AI-Generated Draft
    
    Used when an agent acts on an AI-generated draft. Allows the agent to either approve it
    for sending to the customer, request additional information before responding, or discard
    it if they want to draft a custom response. The agent can also edit the content before approval.
    
    Attributes:
        content: Optional edited/revised draft content (if agent modified it)
        status: Action to take on draft (pending=in progress, accepted=approve & send to customer,
                discarded=reject draft and start over)
    """
    content: str | None = None
    status: Literal["pending", "accepted", "discarded"] | None = None 


class GenerateDraftResponse(BaseModel):
    """
    API RESPONSE: Coverage Recommendation Generation Endpoint
    
    Response returned by the "generate draft" API endpoint. Contains both the claim/ticket
    reference and the generated draft so the frontend receives all necessary data in one response.
    
    Attributes:
        ticket_id: ID of the claim for which the draft was generated
        draft: The generated DraftResponse object containing the recommendation
    """
    ticket_id: int
    draft: DraftResponse


class KnowledgeIngestRequest(BaseModel):
    """
    KNOWLEDGE BASE: Policy Document Ingestion Request
    
    Used to upload/index new policy documents into the RAG system. Policies, coverage guides,
    and rules are parsed, chunked, and stored in the vector database so the AI can retrieve
    them when generating recommendations.
    
    Attributes:
        clear_existing: If True, deletes all existing knowledge before ingesting new documents
                       (useful for full knowledge base refreshes)
    """
    clear_existing: bool = False


class KnowledgeIngestResponse(BaseModel):
    """
    KNOWLEDGE BASE: Ingestion Result Summary
    
    Returns statistics about the knowledge base ingestion operation, showing how much
    data was processed and indexed.
    
    Attributes:
        file_indexed: Number of policy documents processed
        chunks_indexed: Total number of text chunks created (after chunking for RAG)
        collection_count: Total number of documents now in the vector database
    """
    file_indexed: int
    chunks_indexed: int
    collection_count: int


class CustomerMemoriesResponse(BaseModel):
    """
    MEMORY SYSTEM: Customer History Retrieval Response
    
    Returns all stored memories for a specific customer from the LangMem system.
    Memories are used to provide context about past interactions, claims, preferences, etc.
    when generating new recommendations.
    
    Attributes:
        customer_id: ID of the customer
        customer_email: Customer's email address
        memories: List of stored memory records (each is a past interaction/fact about customer)
    """
    customer_id: int
    customer_email: EmailStr
    memories: list[dict[str, Any]]


class CustomerMemorySearchResponse(BaseModel):
    """
    MEMORY SYSTEM: Customer Memory Search Results
    
    Returns results when searching for specific memories relevant to a claim.
    Unlike CustomerMemoriesResponse which returns ALL memories, this returns only
    the top matching memories for a given query (more efficient for large customer histories).
    
    Attributes:
        customer_id: ID of the customer
        customer_email: Customer's email address
        query: The search query that was executed
        results: List of matching memory records ranked by relevance
    """
    customer_id: int
    customer_email: EmailStr
    query: str
    results: list[dict[str, Any]] 


