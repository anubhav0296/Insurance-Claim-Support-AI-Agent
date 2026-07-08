# Insurance Claim Support AI Agent - Schema Architecture Guide

## Overview

This document explains the data schemas used in the Insurance Claim Support AI Agent workbench. The schemas are Pydantic models that define the contract between frontend, backend services, and the LLM integration layer.

---

## System Workflow

```
┌─────────────────────────────────────────────────────────────────────────┐
│ SECTION 1: CUSTOMER SIDE - CLAIM REGISTRATION                           │
│                                                                          │
│ Customer fills form → TicketCreateRequest → Stored as Ticket            │
│ (email, name, company, subject, description, priority, auto_generate)  │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────┐
│ SECTION 2: AGENT SIDE - CLAIMS DASHBOARD                                │
│                                                                          │
│ Display all claims → TicketResponse (with status, timestamps, etc.)    │
│ Agent clicks a claim → Detailed claim view                             │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────┐
│ COVERAGE RECOMMENDATION GENERATION                                       │
│                                                                          │
│ 1. Gather context:                                                      │
│    - Customer memory (LangMem) → CustomerMemoriesResponse              │
│    - Policy knowledge (RAG) → KnowledgeIngestResponse                  │
│    - Tool calls (policy lookup, calculations, coverage checks)         │
│                                                                          │
│ 2. Package context → StructuredDraftContext                             │
│    (with DraftSignals, DraftHighlights, DraftToolCall records)         │
│                                                                          │
│ 3. LLM generates recommendation → DraftResponse                         │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────┐
│ AGENT REVIEW & ACTION                                                    │
│                                                                          │
│ Agent sees:                                                             │
│ - Draft content (AI-generated recommendation)                           │
│ - Context (what data was considered - memory hits, knowledge hits)      │
│ - Highlights (key excerpts)                                            │
│ - Signals (how many sources hit, tool call count)                      │
│                                                                          │
│ Agent can:                                                              │
│ - APPROVE (accept draft as-is)                                         │
│ - REQUEST INFO (ask customer for clarification)                        │
│ - DISCARD (reject and write custom response)                           │
│                                                                          │
│ Via: DraftUpdateRequest → Update draft status                          │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Schema Categories

### 1. **CLAIM REGISTRATION SCHEMAS**

#### `TicketCreateRequest`
**Purpose:** Validates and structures customer claim submission

**Key Fields:**
- `customer_email` - Validated email (RFC standard)
- `customer_name` - Optional, extracted if not provided
- `customer_company` - For B2B claims
- `subject` - Claim title (3+ chars)
- `description` - Detailed narrative (10+ chars)
- `priority` - Urgency level (low/medium/high/urgent)
- `auto_generate` - Flag to auto-create draft on submission

**When Used:** When customer submits claim from frontend
**Stored As:** Ticket in database

---

#### `TicketResponse`
**Purpose:** Returns complete claim information to agent dashboard

**Key Fields:**
- `id` - Unique claim identifier
- `customer_id` - Link to customer record
- `status` - Current state (registered, assigned, in_progress, resolved, closed)
- `created_at` / `updated_at` - ISO-8601 timestamps
- All fields from TicketCreateRequest plus database metadata

**When Used:** 
- When loading claims list for agent dashboard
- When agent clicks on a claim to view details

---

### 2. **DRAFT GENERATION SCHEMAS**

The draft generation flow involves multiple schemas that package context for the LLM:

#### `DraftSignals`
**Purpose:** Quantitative metrics of knowledge sources used

**Tracks:**
- `memory_hit_count` - How many similar past cases were found
- `knowledge_hit_count` - How many policy documents matched
- `tool_call_count` - How many external tools were executed
- `tool_error_count` - How many tools failed
- `knowledge_sources` - Specific document IDs cited

**Why It Matters:** Helps agents understand data quality behind recommendation

---

#### `DraftHighlights`
**Purpose:** Human-readable excerpts from each knowledge source type

**Contains:**
- `memory` - Past customer interactions (e.g., "Customer had similar claim in 2023")
- `knowledge` - Policy clauses cited (e.g., "Section 5.2: Coverage limit $50,000")
- `tools` - Tool execution results (e.g., "Coverage verified: Active policy found")

**Why It Matters:** Agents can see the "why" behind AI reasoning

---

#### `DraftToolCall`
**Purpose:** Records a single external tool invocation during draft generation

**Contains:**
- `tool_name` - Name of tool (e.g., "policy_lookup", "coverage_calculator")
- `arguments` - Input parameters sent to tool
- `status` - Result status (success/failed/partial)
- `output` - Structured result
- `output_text` - Human-readable output

**Example Use Case:** Agent can see that a "coverage_calculator" tool was called with specific loss amount and returned coverage eligibility

---

#### `StructuredDraftContext`
**Purpose:** Complete context package sent to LLM for draft generation

**The "Source of Truth" containing:**
- `ticket` - The claim being addressed
- `customer` - Customer profile and preferences
- `signals` - Quantitative source metrics (DraftSignals)
- `highlights` - Human-readable excerpts (DraftHighlights)
- `memory_hits` - Retrieved past cases from LangMem
- `knowledge_hits` - Retrieved policy documents from RAG
- `tool_calls` - List of all tool executions (DraftToolCall objects)
- `errors` - Any failures encountered

**Shown To Agent:** When reviewing AI draft, agent can expand to see exactly what data LLM considered

---

#### `DraftResponse`
**Purpose:** The AI-generated coverage recommendation

**Contains:**
- `content` - The actual recommendation text
- `context_used` - Complete StructuredDraftContext
- `status` - pending/accepted/discarded
- `ticket_id` - Link to claim

**Workflow:**
1. System generates DraftResponse
2. Agent reviews content and context
3. Agent updates status via DraftUpdateRequest

---

#### `DraftUpdateRequest`
**Purpose:** Agent's action on AI-generated draft

**Agent Can:**
- Edit `content` if they want to modify the draft
- Set `status` to:
  - **"accepted"** - Approve and send to customer
  - **"discarded"** - Reject and write custom response
  - **"pending"** - Keep in progress

---

#### `GenerateDraftResponse`
**Purpose:** API endpoint response for draft generation

**Returns:**
- `ticket_id` - Reference to claim
- `draft` - The DraftResponse object

**Used By:** Frontend to populate recommendation UI after clicking "Generate Coverage Recommendation"

---

### 3. **KNOWLEDGE BASE SCHEMAS**

#### `KnowledgeIngestRequest`
**Purpose:** Upload/index policy documents into RAG system

**Fields:**
- `clear_existing` - If True, delete old knowledge before ingesting new

**Workflow:**
1. Admin/system uploads policy PDFs/documents
2. System parses, chunks, and embeds them
3. Vector database stores chunks for semantic search

---

#### `KnowledgeIngestResponse`
**Purpose:** Statistics about ingestion operation

**Metrics:**
- `file_indexed` - Number of documents processed
- `chunks_indexed` - Number of text chunks created (after chunking)
- `collection_count` - Total documents now in vector DB

**Example:** Ingesting 10 policy PDFs might create 250 chunks, now having 1,500 total chunks in knowledge base

---

### 4. **MEMORY SYSTEM SCHEMAS**

#### `CustomerMemoriesResponse`
**Purpose:** All stored memories for a customer

**Contains:**
- `customer_id` - Which customer
- `memories` - Complete list of past interactions, preferences, history

**Use Case:** When system needs full customer context for recommendations

---

#### `CustomerMemorySearchResponse`
**Purpose:** Search results for specific memories

**Contains:**
- `query` - The search text used
- `results` - Top matching memories ranked by relevance

**Why Different:** Returns only relevant memories (more efficient than loading all)

**Use Case:** "Find similar past claims from this customer" → returns top 5 matches

---

## Field Validation Rules

| Schema | Field | Validation |
|--------|-------|-----------|
| TicketCreateRequest | customer_email | Valid RFC email format |
| TicketCreateRequest | subject | Minimum 3 characters |
| TicketCreateRequest | description | Minimum 10 characters |
| TicketCreateRequest | priority | Literal: low/medium/high/urgent |
| DraftUpdateRequest | status | Literal: pending/accepted/discarded |
| TicketResponse | status | Expected: registered/assigned/in_progress/resolved/closed |

---

## Data Flow Example: Agent Reviews a Claim

```python
# 1. Agent loads claims list
GET /api/claims
→ Returns: List[TicketResponse]

# 2. Agent clicks a claim
GET /api/claims/{ticket_id}
→ Returns: TicketResponse

# 3. Agent clicks "Generate Coverage Recommendation"
POST /api/claims/{ticket_id}/generate-draft
→ System internally:
   - Retrieves customer memories → CustomerMemoriesResponse
   - Searches knowledge base → KnowledgeIngestResponse
   - Executes tools → DraftToolCall[]
   - Packages all → StructuredDraftContext
   - Calls LLM with context
   - Creates DraftResponse
→ Returns: GenerateDraftResponse
   {
     ticket_id: 123,
     draft: {
       id: 456,
       ticket_id: 123,
       content: "Based on policy review, we can approve...",
       context_used: StructuredDraftContext{...},
       status: "pending",
       created_at: "2024-05-24T..."
     }
   }

# 4. Agent reviews draft and content/context/highlights visible in UI

# 5. Agent approves draft
PUT /api/drafts/{draft_id}
Body: DraftUpdateRequest {
  content: "Based on policy review, we can approve...",  # Optional edit
  status: "accepted"
}
→ Draft is marked accepted, sent to customer

# OR Agent rejects draft
PUT /api/drafts/{draft_id}
Body: DraftUpdateRequest {
  status: "discarded"
}
→ Agent writes custom response instead
```

---

## Schema Design Principles

### 1. **Clear Separation of Concerns**
- Request schemas (CreateRequest) for input
- Response schemas (Response) for output
- Intermediate schemas (Signals, Highlights, ToolCall) for context assembly

### 2. **Backward Compatibility**
- StructuredDraftContext has `version` field for future schema changes
- Flexible dict fields (`dict[str, Any]`) allow nested data without strict schema

### 3. **Transparency & Explainability**
- DraftSignals, DraftHighlights, and DraftToolCall provide visibility into AI reasoning
- Agents can understand exactly which sources influenced the recommendation

### 4. **Data Validation**
- Pydantic validates all inputs (email format, string lengths, literal values)
- Prevents invalid data from entering system

### 5. **Nested Composition**
- StructuredDraftContext contains DraftSignals, DraftHighlights, DraftToolCall
- Hierarchical structure reflects information hierarchy

---

## Common Patterns

### Pattern 1: Reading Customer Context
```python
# Get all customer memories
GET /api/customers/{customer_id}/memories
→ CustomerMemoriesResponse

# Search specific memories
GET /api/customers/{customer_id}/memories/search?query=accident
→ CustomerMemorySearchResponse
```

### Pattern 2: Managing Knowledge Base
```python
# Ingest new policies
POST /api/admin/knowledge/ingest
Body: KnowledgeIngestRequest { clear_existing: true }
→ KnowledgeIngestResponse

# Returns: {file_indexed: 15, chunks_indexed: 542, collection_count: 2847}
```

### Pattern 3: Draft Lifecycle
```
TicketCreateRequest
  ↓
  ✓ Stored as Ticket
  ↓
[If auto_generate = true]
  ↓
  → Gather context (memories + knowledge + tools)
  → Package as StructuredDraftContext
  → LLM generates response
  ↓
DraftResponse created (status="pending")
  ↓
Agent reviews: DraftResponse.content and DraftResponse.context_used
  ↓
Agent acts: DraftUpdateRequest (status="accepted" or "discarded")
```

---

## Key Takeaways

1. **TicketCreateRequest/Response**: Claim registration and display
2. **Draft schemas**: AI recommendation generation with full context transparency
3. **Knowledge schemas**: Policy management for RAG system
4. **Memory schemas**: Customer history retrieval
5. **All schemas are Pydantic models**: Automatic validation, serialization, and API documentation

---

## File Location

All schemas defined in: `customer_support_agent/schemas/api.py`

Each class has detailed docstrings explaining:
- Purpose and workflow
- All attributes with descriptions
- When and how it's used in the system
