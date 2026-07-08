# Insurance Claim Support Agent - Schema Quick Reference

## Schema at a Glance

### **Section 1: Customer Registration**
```
TicketCreateRequest
├─ customer_email ✓ (validated)
├─ customer_name
├─ customer_company
├─ subject ✓ (min 3 chars)
├─ description ✓ (min 10 chars)
├─ priority (low/medium/high/urgent)
└─ auto_generate (bool)
```

### **Section 2: Agent Dashboard**
```
TicketResponse
├─ id (claim identifier)
├─ customer_id (FK)
├─ customer_email, name, company
├─ subject, description
├─ status ⭐ (registered/assigned/in_progress/resolved/closed)
├─ priority
├─ created_at (ISO-8601)
└─ updated_at (ISO-8601)
```

### **Coverage Recommendation Generation**

**1. Context Assembly Phase**

```
CustomerMemoriesResponse              KnowledgeIngestResponse
├─ customer_id                        ├─ file_indexed (count)
├─ customer_email                     ├─ chunks_indexed (count)
└─ memories (List[dict])              └─ collection_count (count)

CustomerMemorySearchResponse
├─ customer_id
├─ customer_email
├─ query (search text)
└─ results (List[dict]) ← ranked by relevance
```

**2. Context Packaging Phase**

```
StructuredDraftContext
├─ version (2)
├─ ticket (dict)
├─ customer (dict)
├─ signals ──────────────────── DraftSignals
│                               ├─ memory_hit_count
│                               ├─ knowledge_hit_count
│                               ├─ tool_call_count
│                               ├─ tool_error_count
│                               └─ knowledge_sources[]
├─ highlights ──────────────── DraftHighlights
│                               ├─ memory[] (excerpts)
│                               ├─ knowledge[] (excerpts)
│                               └─ tools[] (excerpts)
├─ memory_hits (List[dict]) ─── from LangMem
├─ knowledge_hits (List[dict]) ─ from RAG
├─ tool_calls ──────────────── List[DraftToolCall]
│                               ├─ tool_name
│                               ├─ tool_call_id
│                               ├─ arguments (dict)
│                               ├─ status
│                               ├─ summary
│                               ├─ output (dict)
│                               └─ output_text
└─ errors (List[str])
```

**3. Draft Generation Phase**

```
DraftResponse
├─ id (draft identifier)
├─ ticket_id (FK)
├─ content ⭐ (AI-generated recommendation text)
├─ context_used (StructuredDraftContext)
├─ status (pending/accepted/discarded)
└─ created_at (ISO-8601)
```

**4. API Response**

```
GenerateDraftResponse
├─ ticket_id
└─ draft (DraftResponse)
```

### **Agent Actions on Draft**

```
DraftUpdateRequest
├─ content (optional, for editing)
└─ status (pending/accepted/discarded)
```

### **Knowledge Base Management**

```
KnowledgeIngestRequest          KnowledgeIngestResponse
├─ clear_existing (bool)   →    ├─ file_indexed
                                 ├─ chunks_indexed
                                 └─ collection_count
```

---

## API Endpoint → Schema Mapping

| Endpoint | Method | Request Schema | Response Schema |
|----------|--------|----------------|-----------------|
| `/api/claims` | POST | TicketCreateRequest | TicketResponse |
| `/api/claims` | GET | - | List[TicketResponse] |
| `/api/claims/{id}` | GET | - | TicketResponse |
| `/api/claims/{id}/generate-draft` | POST | - | GenerateDraftResponse |
| `/api/drafts/{id}` | PUT | DraftUpdateRequest | DraftResponse |
| `/api/customers/{id}/memories` | GET | - | CustomerMemoriesResponse |
| `/api/customers/{id}/memories/search` | GET | ?query=text | CustomerMemorySearchResponse |
| `/api/admin/knowledge/ingest` | POST | KnowledgeIngestRequest | KnowledgeIngestResponse |

---

## Key Fields Explained

### Priority Levels
```
"low"     → Non-urgent, can be handled in regular queue
"medium"  → Standard priority (default)
"high"    → Urgent, should be addressed soon
"urgent"  → Critical, immediate attention required
```

### Claim Status States
```
"registered"    → Just submitted by customer
"assigned"      → Assigned to an agent
"in_progress"   → Agent actively working on it
"resolved"      → Issue addressed, awaiting closure
"closed"        → Claim fully processed and closed
```

### Draft Status States
```
"pending"       → Generated, awaiting agent review
"accepted"      → Agent approved, sent to customer
"discarded"     → Agent rejected, will write custom response
```

### Tool Call Status
```
"success"       → Tool executed successfully
"failed"        → Tool execution failed
"partial"       → Tool partially succeeded (some data missing)
```

---

## Data Validation Quick Check

| Field | Type | Validation | Notes |
|-------|------|-----------|-------|
| customer_email | EmailStr | RFC 5321 | Required |
| subject | str | min 3 chars | Prevents empty/minimal input |
| description | str | min 10 chars | Ensures meaningful context |
| priority | Literal | low/medium/high/urgent | Only 4 options |
| auto_generate | bool | True/False | Default: True |
| status | str | Expected values as per state machine | Validated in DB |
| draft status | Literal | pending/accepted/discarded | Only 3 options |

---

## Example Usage Scenarios

### Scenario 1: Customer Submits a Claim
```python
# Frontend sends:
request = TicketCreateRequest(
    customer_email="john@example.com",
    customer_name="John Doe",
    subject="Car insurance claim",
    description="My car was hit in a parking lot on May 23rd",
    priority="high",
    auto_generate=True  # Auto-generate recommendation
)

# Backend returns:
response: TicketResponse
response.id = 12345
response.status = "registered"
response.created_at = "2024-05-24T12:29:38Z"
```

### Scenario 2: Agent Generates Coverage Recommendation
```python
# Agent clicks "Generate Draft" for ticket 12345

# System gathers:
1. CustomerMemoriesResponse (3 past claims found)
2. Knowledge hits (5 policy sections matched)
3. Tool calls (policy_lookup: success, coverage_calculator: success)

# Returns:
GenerateDraftResponse(
    ticket_id=12345,
    draft=DraftResponse(
        content="Based on review, we can approve coverage...",
        context_used=StructuredDraftContext(
            signals=DraftSignals(
                memory_hit_count=3,
                knowledge_hit_count=5,
                tool_call_count=2
            ),
            highlights=DraftHighlights(
                memory=["2021: Similar claim approved"],
                knowledge=["Section 5.2: Full coverage applies"]
            ),
            tool_calls=[...]
        ),
        status="pending"
    )
)
```

### Scenario 3: Agent Reviews and Approves Draft
```python
# Agent clicks "Approve" button

# Frontend sends:
update = DraftUpdateRequest(
    status="accepted"
    # content unchanged (agent didn't edit)
)

# Backend:
- Marks draft.status = "accepted"
- Sends recommendation to customer
- Updates ticket.status = "resolved"
```

### Scenario 4: Admin Ingests New Policy Documents
```python
# Admin uploads 10 new policy PDFs

# Request:
request = KnowledgeIngestRequest(clear_existing=False)

# Response:
response = KnowledgeIngestResponse(
    file_indexed=10,
    chunks_indexed=423,  # PDFs split into 423 chunks
    collection_count=8947  # Now 8947 chunks total in KB
)
```

---

## Common Mistakes to Avoid

❌ **Don't:**
- Send TicketResponse as request body (it's response-only)
- Omit customer_email (required for validation)
- Create subject < 3 chars or description < 10 chars
- Use arbitrary status values (must match state machine)
- Send DraftUpdateRequest with both content and no status change

✅ **Do:**
- Use TicketCreateRequest for creating claims
- Include clear, descriptive subject and description
- Use predefined priority and status values
- Review context_used to understand AI reasoning
- Update draft status to either "accepted" or "discarded"

---

## Schema File Location
📍 `customer_support_agent/schemas/api.py`

## Full Documentation
📖 `docs/SCHEMA_GUIDE.md`

---

**Last Updated:** May 24, 2024
**Schema Version:** 2.0
