# Quick Reference Guide - Insurance Claim Support AI Agent

## Module Map

| Module | Purpose | Key Classes/Functions |
|--------|---------|----------------------|
| `core/` | Configuration | `Settings`, `get_settings()`, `ensure_directories()` |
| `repositories/sqlite/` | Data Access | `CustomersRepository`, `TicketRepository`, `DraftsRepository` |
| `schemas/` | API Contracts | `TicketCreateRequest`, `TicketResponse`, `DraftResponse` |
| `services/` | Business Logic | Claim processing, draft generation, memory management |
| `integrations/` | External APIs | LLM clients, embeddings, RAG, memory systems |
| `api/` | REST Endpoints | `/tickets`, `/drafts`, `/customers`, `/knowledge` |

## Database Schema

### Customers
```sql
id | email (UNIQUE) | name | company | created_at
```

### Tickets (Claims)
```sql
id | customer_id | subject | description | status | priority | created_at | updated_at*
```
*Auto-updated by trigger

### Drafts
```sql
id | ticket_id | content | context_used | status | created_at
```

## Key Configuration

| Setting | Default | Purpose |
|---------|---------|---------|
| `groq_model` | llama-3.1-8b-instant | LLM to use |
| `llm_temperature` | 0.2 | LLM determinism (0=factual, 1=creative) |
| `rag_chunk_size` | 800 | Policy document chunk size |
| `rag_chunk_overlap` | 120 | Overlap between chunks |
| `rag_top_k` | 4 | Top policies to retrieve |
| `mem0_top_k` | 5 | Top customer memories to retrieve |

## API Quick Start

### Create Claim
```bash
POST /tickets
{
  "customer_email": "user@example.com",
  "customer_name": "John Doe",
  "subject": "Car Damage Claim",
  "description": "Hit a pole in parking lot",
  "priority": "high",
  "auto_generate": true
}
```

### List Claims
```bash
GET /tickets?limit=20
```

### Get Claim Details
```bash
GET /tickets/{id}
```

### Generate Draft
```bash
POST /tickets/{id}/generate-draft
```

### Get Draft
```bash
GET /drafts/{id}
```

### Approve Draft
```bash
POST /drafts/{id}/approve
```

### Edit and Approve Draft
```bash
PUT /drafts/{id}
{
  "content": "Edited response...",
  "status": "accepted"
}
```

## Workflow Sequence

```
1. Customer Submits Claim
   POST /tickets
   ↓
2. Agent Reviews in Dashboard
   GET /tickets → List all claims
   GET /tickets/{id} → View details
   ↓
3. AI Generates Recommendation
   POST /tickets/{id}/generate-draft
   ↓
4. Agent Reviews Draft
   GET /drafts/{id}
   Sees highlights, signals, context
   ↓
5. Agent Approves or Edits
   PUT /drafts/{id} (edit)
   POST /drafts/{id}/approve
   ↓
6. Draft Sent to Customer
   Auto-email or manual send
   ↓
7. Memory Updated
   Interaction stored for future context
```

## Context Sources (Draft Generation)

### 1. Customer Memory (LangMem)
- What: Past claims, interactions, preferences
- Retrieved: Top `mem0_top_k=5` similar memories
- Query: Claim description

### 2. Policy Knowledge (RAG)
- What: Insurance policies, coverage rules, limits
- Retrieved: Top `rag_top_k=4` relevant policy chunks
- Process: Split docs into 800-char chunks, embed, vector search

### 3. Tool Results
- What: Policy lookups, coverage calculations, verifications
- Retrieved: Results from applicable tools
- Examples: "Coverage limit: $50k", "Claim denied reason: X"

## Data Models

### DraftSignals
Quantitative metrics about context used:
```python
{
    "memory_hit_count": 5,        # Memories retrieved
    "knowledge_hit_count": 3,     # Policies retrieved
    "tool_call_count": 2,         # Tools executed
    "tool_error_count": 0,        # Tools that failed
    "knowledge_sources": ["doc1", "doc2"]  # Which docs
}
```

### DraftHighlights
Human-readable excerpts from each source:
```python
{
    "memory": [
        "Previously had similar claim in 2022",
        "Policy has $50k coverage limit"
    ],
    "knowledge": [
        "Policy #ABC covers collision damage",
        "Exclusion: user negligence"
    ],
    "tools": [
        "Coverage verified: $50,000 limit",
        "Deductible: $500"
    ]
}
```

## Status Values

### Ticket Status
- `open`: Newly submitted
- `assigned`: Assigned to agent
- `in_progress`: Agent working on it
- `resolved`: Agent resolved
- `closed`: Customer confirmed

### Draft Status
- `pending`: Under agent review
- `accepted`: Agent approved, sent to customer
- `discarded`: Agent rejected, will draft custom

### Priority Levels
- `low`: Can wait
- `medium`: Standard processing
- `high`: Faster response needed
- `urgent`: Immediate attention

## Common Queries

### Get customer with all claims
```python
customer = customers_repo.get_by_email(email)
tickets = [t for t in tickets_repo.list() if t['customer_id'] == customer['id']]
```

### Get all drafts for a ticket
```python
# Database doesn't track multiple drafts per ticket currently
# Latest draft only:
draft = drafts_repo.get_latest_for_tickets(ticket_id)
```

### Get draft with full context
```python
context = drafts_repo.get_ticket_and_customer_by_draft(draft_id)
# Returns: draft, ticket, customer data in one query
```

## Error Handling

All API errors follow format:
```json
{
  "error": "Error message",
  "code": "ERROR_CODE",
  "details": {}
}
```

Common codes:
- `TICKET_NOT_FOUND`: Ticket ID doesn't exist
- `CUSTOMER_NOT_FOUND`: Customer ID doesn't exist
- `DRAFT_NOT_FOUND`: Draft ID doesn't exist
- `INVALID_REQUEST`: Validation error
- `LLM_ERROR`: LLM API failed
- `RAG_ERROR`: Vector DB error
- `DB_ERROR`: Database error

## Environment Variables

```bash
# LLM
GROQ_API_KEY=xxx
GROQ_MODEL=llama-3.1-8b-instant
LLM_TEMPERATURE=0.2

# Embeddings
GOOGLE_API_KEY=xxx
GOOGLE_EMBEDDING_MODEL=gemini-embedding-001

# API
API_HOST=0.0.0.0
API_PORT=8000

# Optional
OPENAI_API_KEY=xxx
ENABLE_LOCAL_EMBEDDINGS=false
```

## Directory Structure

```
project_root/
├── customer_support_agent/      # Main package
│   ├── core/                    # Configuration
│   ├── repositories/            # Data access
│   ├── schemas/                 # Pydantic models
│   ├── services/                # Business logic
│   ├── integrations/            # External APIs
│   └── api/                     # REST endpoints
├── knowledge_base/              # Policy documents
├── data/                        # Runtime storage
│   ├── support.db              # SQLite database
│   ├── chroma_rag/             # RAG vector DB
│   └── chroma_mem0/            # Memory vector DB
├── docs/                        # Documentation
└── main.py                      # Entry point
```

## Useful Commands

```bash
# Initialize database
python -c "from customer_support_agent.repositories.sqlite import init_db; init_db()"

# Query database
sqlite3 data/support.db "SELECT * FROM tickets;"

# Check settings
python -c "from customer_support_agent.core import get_settings; print(get_settings().groq_model)"

# Run server
python -m uvicorn customer_support_agent.api:app --reload

# Test API
curl http://localhost:8000/health
```

## Key Concepts

**LangMem**: Long-term memory system storing customer interactions for context
**RAG**: Retrieval-Augmented Generation using policy documents as knowledge base
**Context**: Combination of memory hits + knowledge hits + tool results for LLM
**Draft**: AI-generated response recommendation for agent to approve/edit
**Signals**: Metadata about which sources contributed to draft
**Highlights**: Human-readable excerpts showing why draft was generated

## Performance Tips

- Reduce `rag_top_k` if search is slow (default: 4)
- Reduce `mem0_top_k` for faster memory retrieval (default: 5)
- Increase `rag_chunk_size` for faster processing (default: 800)
- Reduce `chunk_overlap` to reduce memory usage (default: 120)
- Keep `llm_temperature` low (0.0-0.3) for factual responses

---

For detailed documentation, see `CODEBASE_GUIDE.md`
