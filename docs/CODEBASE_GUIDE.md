# Insurance Claim Support AI Agent - Codebase Documentation

## Project Overview

This project implements an **Intelligent Insurance Claim Support AI Agent** with Long-Term Memory (LangMem) and Retrieval-Augmented Generation (RAG) capabilities. The agent assists support agents in responding to customer insurance claims by:

1. **Retrieving customer context** (past claims, preferences, history)
2. **Searching policy knowledge** (coverage rules, limits, conditions)
3. **Generating intelligent responses** using LLMs (Groq/OpenAI/Google)
4. **Presenting recommendations to agents** for review and approval

## Architecture Overview

### Directory Structure

```
customer_support_agent/
├── core/              # Application configuration and settings
├── repositories/      # Data access layer (SQLite)
├── schemas/           # Pydantic models for API contracts
├── services/          # Business logic layer
├── integrations/      # External LLM and RAG integrations
├── api/               # FastAPI REST endpoints
├── knowledge_base/    # Policy documents (for RAG ingestion)
└── __init__.py        # Package definition with architecture overview
```

## Core Modules

### 1. **Core Module** (`customer_support_agent/core/`)
**Purpose:** Application configuration and initialization

**Key Components:**
- `Settings`: Pydantic configuration class managing:
  - LLM settings (Groq API key, model, temperature)
  - Embedding settings (Google Gemini embeddings)
  - Storage paths (SQLite DB, ChromaDB stores)
  - RAG configuration (chunk size, chunk overlap, top-k)
  - Memory settings (customer memory top-k)
  - API configuration (host, port)

**Key Functions:**
- `get_settings()`: Returns singleton Settings instance (cached)
- `ensure_directories()`: Creates required directories at startup
- `Settings.resolve()`: Resolves relative paths to absolute
- `Settings.effective_google_embedding_model`: Auto-upgrades deprecated embedding models

**Usage Example:**
```python
from customer_support_agent.core import get_settings

settings = get_settings()
print(settings.groq_model)  # "llama-3.1-8b-instant"
print(settings.db_file)     # Absolute path to database
```

---

### 2. **Repositories Module** (`customer_support_agent/repositories/`)
**Purpose:** Data access layer for SQLite database

**Database Schema:**

#### Customers Table
```sql
CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    name TEXT,
    company TEXT,
    created_at TIMESTAMP
);
```

#### Tickets Table (Claims)
```sql
CREATE TABLE tickets (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER REFERENCES customers(id),
    subject TEXT,
    description TEXT,
    status TEXT,           -- 'open', 'assigned', 'in_progress', 'resolved', 'closed'
    priority TEXT,         -- 'low', 'medium', 'high', 'urgent'
    created_at TIMESTAMP,
    updated_at TIMESTAMP   -- Auto-updated by trigger
);
```

#### Drafts Table (AI Responses)
```sql
CREATE TABLE drafts (
    id INTEGER PRIMARY KEY,
    ticket_id INTEGER REFERENCES tickets(id),
    content TEXT,          -- AI-generated response
    context_used TEXT,     -- JSON with context metadata
    status TEXT,           -- 'pending', 'accepted', 'discarded'
    created_at TIMESTAMP
);
```

**Repository Classes:**

#### CustomersRepository
```python
def create_or_get(email, name=None, company=None) -> dict
def get_by_id(customer_id) -> dict | None
def get_by_email(email) -> dict | None
```

#### TicketRepository
```python
def create(customer_id, subject, description, priority='medium', status='open') -> dict
def list(limit=100) -> list[dict]           # With customer join
def get_by_id(ticket_id) -> dict | None     # With customer join
def set_status(ticket_id, status) -> dict   # With auto-updated timestamp
def count_open_for_customer(email) -> int
```

#### DraftsRepository
```python
def create(ticket_id, content, context_used=None, status='pending') -> dict
def get_latest_for_tickets(ticket_id) -> dict | None
def get_by_id(draft_id) -> dict | None
def update(draft_id, content=None, status=None) -> dict | None
def get_ticket_and_customer_by_draft(draft_id) -> dict | None  # Full context join
```

**Key Utilities:**
- `connect()`: Creates SQLite connection with proper config
- `row_to_dict()`: Converts sqlite3.Row to dict
- `init_db()`: Initializes schema and creates tables

---

### 3. **Schemas Module** (`customer_support_agent/schemas/`)
**Purpose:** Pydantic models for API validation and serialization

**Schema Categories:**

#### Section 1: Customer Claims (Tickets)
- `TicketCreateRequest`: Claim submission from customer
- `TicketResponse`: Claim display to agent

#### Section 2: Context Tracking (For Draft Generation)
- `DraftSignals`: Quantitative metrics (memory hits, knowledge hits, tool calls)
- `DraftHighlights`: Human-readable excerpts used in generation
- `DraftToolCall`: Individual tool invocation record

#### Section 3: AI Draft Response
- `StructuredDraftContext`: Complete context used by LLM
- `DraftResponse`: Generated draft with content and context
- `DraftUpdateRequest`: Agent action on draft (approve/edit/discard)
- `GenerateDraftResponse`: API response with draft

#### Section 4: Knowledge Base Management
- `KnowledgeIngestRequest`: Upload policy documents
- `KnowledgeIngestResponse`: Ingestion results

#### Section 5: Customer Memory System
- `CustomerMemoriesResponse`: All customer memories
- `CustomerMemorySearchResponse`: Relevant memory search results

---

### 4. **Integrations Module** (`customer_support_agent/integrations/`)
**Purpose:** External system connectors (LLMs, embeddings, RAG, memory)

**Services Integrated:**

1. **LLM Services**
   - Groq API: Fast open-source Llama 3.1 (8B)
   - OpenAI API: GPT models
   - Google Gemini: Text generation

2. **Embeddings**
   - Google Gemini Embeddings: Generate vectors for RAG
   - Local Embeddings: Self-hosted option

3. **Vector Databases**
   - ChromaDB for RAG: Store policy documents
   - ChromaDB for Memory: Store customer history

4. **External Tools**
   - Policy lookup tools
   - Coverage calculators
   - Verification APIs

**Configuration:** Via environment variables in `.env`

---

### 5. **Services Module** (`customer_support_agent/services/`)
**Purpose:** Business logic layer orchestrating repositories and integrations

**Typical Service Pattern:**
```python
class ClaimProcessingService:
    def __init__(self, repositories, integrations):
        self.customer_repo = repositories.customers
        self.ticket_repo = repositories.tickets
        self.draft_repo = repositories.drafts
        self.llm = integrations.llm
        self.rag = integrations.rag
        self.memory = integrations.memory
    
    def process_claim(self, request):
        # 1. Create/get customer
        # 2. Create ticket
        # 3. Optionally generate draft
        # 4. Retrieve context (memory, policies, tools)
        # 5. Return results
```

---

### 6. **API Module** (`customer_support_agent/api/`)
**Purpose:** FastAPI REST endpoints for frontend integration

**Endpoint Categories:**

1. **Claims API**
   - `POST /tickets`: Submit new claim
   - `GET /tickets`: List claims (agent dashboard)
   - `GET /tickets/{id}`: Get claim details
   - `PATCH /tickets/{id}/status`: Update status

2. **Drafts API**
   - `POST /tickets/{id}/generate-draft`: Generate recommendation
   - `GET /drafts/{id}`: Get draft
   - `PUT /drafts/{id}`: Edit draft
   - `POST /drafts/{id}/approve`: Approve & send
   - `POST /drafts/{id}/discard`: Reject

3. **Customer Memory API**
   - `GET /customers/{id}/memories`: Get history
   - `POST /customers/{id}/memories/search`: Search memories

4. **Knowledge Base API**
   - `POST /knowledge/ingest`: Upload policies
   - `GET /knowledge/search`: Search policies

5. **System API**
   - `GET /health`: Health check
   - `GET /status`: System status

---

## Data Flow: Complete Claim Processing Workflow

### 1. **Claim Submission**
```
Customer fills claim form
    ↓
POST /tickets (TicketCreateRequest)
    ↓
Service: Create/get customer
Service: Create ticket
Service: Optionally generate draft
    ↓
Response: TicketResponse + Draft
    ↓
Agent sees claim in dashboard
```

### 2. **Draft Generation**
```
Agent clicks "Generate Draft"
    ↓
Service retrieves context:
  - Customer memory: Past claims, preferences (LangMem)
  - Policies: Relevant coverage rules (RAG)
  - Tools: Policy lookups, calculations
    ↓
Service calls LLM with context + claim
    ↓
LLM generates recommendation
    ↓
Service stores draft with context metadata
    ↓
Response: DraftResponse with highlights & signals
```

### 3. **Draft Review & Approval**
```
Agent sees auto-generated draft
  - Highlights: Why the system recommended this
  - Signals: Data sources used (memory, knowledge, tools)
    ↓
Agent can:
  A) Approve draft → Send to customer
  B) Edit draft → Save edits → Approve
  C) Discard draft → Write custom response
    ↓
PUT /drafts/{id} or POST /drafts/{id}/approve
    ↓
Draft status updated (accepted/discarded)
```

### 4. **Memory Update**
```
After agent approves/sends draft
    ↓
Service stores interaction in customer memory
    ↓
Future claims from same customer will have:
  - Similar past interactions as context
  - Previous outcomes and decisions
```

---

## Key Concepts

### Context Sources (For Draft Generation)

1. **LangMem (Customer Memory)**
   - Purpose: Retrieve relevant past customer interactions
   - Data: Previous claims, complaints, preferences, payment history
   - Usage: "What have we dealt with for this customer before?"
   - Config: `mem0_top_k=5` (retrieve top 5 similar memories)

2. **RAG (Policy Knowledge Base)**
   - Purpose: Retrieve relevant insurance policies and rules
   - Data: Policy documents, coverage limits, exclusions, procedures
   - Usage: "What does the policy say about this situation?"
   - Process: 
     - Ingest: Split documents into chunks (chunk_size=800, overlap=120)
     - Embed: Convert to vectors via Gemini embeddings
     - Store: Save to ChromaDB for retrieval
     - Retrieve: Top-k relevant chunks (rag_top_k=4)

3. **Tools**
   - Purpose: Execute specific actions (lookups, calculations, verifications)
   - Examples: Policy lookup, coverage calculator, verification service
   - Results: Structured data added to LLM context

### LLM Integration

- **Primary:** Groq LLM (Llama 3.1 8B, fast/free)
- **Temperature:** 0.2 (deterministic, factual responses)
- **Context:** Combination of memory hits + knowledge hits + tool results
- **Output:** Natural language response recommendation

### Configuration Priority

```
Environment (.env file)
    ↓
Pydantic BaseSettings (with defaults)
    ↓
get_settings() singleton
    ↓
All modules access via get_settings()
```

---

## Development Workflow

### Understanding the Code

1. **Start with Core:** Review `core/settings.py` to understand configuration
2. **Explore Repositories:** Look at `repositories/` to understand data layer
3. **Review Schemas:** Check `schemas/api.py` for API contracts
4. **Trace a Feature:** Pick a workflow (e.g., "generate draft") and trace through:
   - API endpoint (api/)
   - Service logic (services/)
   - Repository calls (repositories/)
   - Database operations (repositories/sqlite/)

### Adding New Features

1. **API Layer:** Add new endpoint in `api/`
2. **Schema Layer:** Add Pydantic model in `schemas/`
3. **Service Layer:** Add business logic in `services/`
4. **Repository Layer:** Add data access in `repositories/` if needed
5. **Test:** Write tests for the workflow

### Modifying Data Model

1. Edit database schema in `repositories/sqlite/base.py` (init_db function)
2. Add repository methods in `repositories/sqlite/` classes
3. Create Pydantic schemas in `schemas/api.py`
4. Update services to use new data

---

## Common Tasks

### Retrieve All Customer Context for a Claim
```python
# Get ticket with customer info
ticket = ticket_repo.get_by_id(ticket_id)

# Get customer memory (LangMem)
memories = memory_service.get_customer_memories(ticket['customer_id'])

# Get relevant policies (RAG)
policies = rag_service.search(query=ticket['description'], top_k=4)

# Get tool results if needed
tool_results = tool_service.execute(claim_data=ticket)

# Combine for LLM context
context = {
    'ticket': ticket,
    'memories': memories,
    'policies': policies,
    'tool_results': tool_results
}
```

### Generate AI Draft
```python
# Get all context (see above)
context = gather_context(ticket_id)

# Call LLM
response = llm.generate(
    prompt=f"Based on this context: {context}. Generate a response to this claim.",
    temperature=0.2
)

# Create draft
draft = drafts_repo.create(
    ticket_id=ticket_id,
    content=response.text,
    context_used=json.dumps(context),
    status='pending'
)

return draft
```

### Update Draft Status
```python
# Approve draft
updated_draft = drafts_repo.update(
    draft_id=draft_id,
    status='accepted'
)

# Or edit and approve
updated_draft = drafts_repo.update(
    draft_id=draft_id,
    content=edited_content,
    status='accepted'
)
```

---

## Environment Setup

### Required Environment Variables (.env)

```
# LLM Configuration
GROQ_API_KEY=your_groq_key
GROQ_MODEL=llama-3.1-8b-instant
LLM_TEMPERATURE=0.2

# Embeddings
GOOGLE_API_KEY=your_google_key
GOOGLE_EMBEDDING_MODEL=gemini-embedding-001
ENABLE_LOCAL_EMBEDDINGS=false

# API
API_HOST=0.0.0.0
API_PORT=8000
DASHBOARD_API_URL=http://localhost:8000
```

### Directory Structure Created at Runtime

```
project_root/
├── data/
│   ├── support.db              # SQLite database
│   ├── chroma_rag/             # RAG vector store (policies)
│   └── chroma_mem0/            # Memory vector store (customer history)
└── knowledge_base/             # Source policy documents
```

---

## Testing the System

### Test Data Flow
1. Create a test claim (POST /tickets)
2. Generate a draft (POST /tickets/{id}/generate-draft)
3. Review draft with context (GET /drafts/{id})
4. Approve or edit (PUT/POST /drafts/{id})
5. Check customer memory update

### Database Inspection
```bash
sqlite3 data/support.db
sqlite> SELECT * FROM tickets JOIN customers ON tickets.customer_id = customers.id;
sqlite> SELECT * FROM drafts;
```

---

## Performance Considerations

### Chunk Size & Overlap (RAG)
- `rag_chunk_size=800`: Document chunks of 800 chars
- `rag_chunk_overlap=120`: 120 char overlap for context
- Adjust based on policy document length

### Memory Retrieval
- `mem0_top_k=5`: Retrieve top 5 similar memories
- Reduce if memory search is slow
- Increase for more context

### LLM Temperature
- `llm_temperature=0.2`: Deterministic, factual (recommended for claims)
- 0.0-0.3: Deterministic (for factual tasks)
- 0.7-1.0: Creative (for ideation tasks)

---

## Troubleshooting

### "Could not import module"
- Ensure `.venv` is activated
- Run `pip install -e .` from project root

### Database errors
- Check `data/support.db` exists (created on first run)
- Verify permissions on `data/` directory
- Run `init_db()` to reset schema

### LLM API errors
- Verify API keys in `.env`
- Check API rate limits
- Ensure network connectivity

### Memory/RAG not returning results
- Check if knowledge base documents were ingested
- Verify vector database at `data/chroma_rag/` and `data/chroma_mem0/`
- Check query similarity score (may be below threshold)

---

This codebase is designed for extensibility. Each module has clear responsibilities, and new features can be added by following the established patterns in API → Service → Repository → Database layers.
