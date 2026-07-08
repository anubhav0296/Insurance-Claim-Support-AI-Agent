# Insurance Claim Workbench - Schema Architecture Diagram

## Complete System Flow with Schemas

```
╔════════════════════════════════════════════════════════════════════════════╗
║                         CUSTOMER SIDE (SECTION 1)                          ║
║                     Claim Registration Interface                            ║
╚════════════════════════════════════════════════════════════════════════════╝

┌─────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│  Customer Form:                                                             │
│  ┌──────────────────────────────────────────────────────────────────┐     │
│  │ Email:          john@example.com                                 │     │
│  │ Name:           John Doe                                         │     │
│  │ Company:        ABC Corp (optional)                              │     │
│  │ Subject:        Car insurance claim                              │     │
│  │ Description:    My car was hit in parking lot on May 23rd...     │     │
│  │ Priority:       High  ▼                                          │     │
│  │ Auto-generate:  ☑                                                │     │
│  │                                                                   │     │
│  │                          [SUBMIT CLAIM]                          │     │
│  └──────────────────────────────────────────────────────────────────┘     │
│                                    ↓                                        │
│                           Validated by Pydantic                             │
│                                    ↓                                        │
│                      TicketCreateRequest                                    │
│                      ├─ customer_email ✓ (RFC format)                       │
│                      ├─ customer_name                                       │
│                      ├─ customer_company                                    │
│                      ├─ subject ✓ (min 3 chars)                             │
│                      ├─ description ✓ (min 10 chars)                        │
│                      ├─ priority (low/medium/high/urgent)                   │
│                      └─ auto_generate = true                                │
│                                    ↓                                        │
│                          Stored in Database                                 │
│                                    ↓                                        │
│                          TicketResponse                                     │
│                          ├─ id: 12345                                       │
│                          ├─ customer_id: 789                                │
│                          ├─ status: "registered" ⭐                         │
│                          ├─ created_at: 2024-05-24T12:29:38Z                │
│                          ├─ updated_at: 2024-05-24T12:29:38Z                │
│                          └─ [all fields from request + db metadata]         │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘

╔════════════════════════════════════════════════════════════════════════════╗
║                          AGENT SIDE (SECTION 2)                            ║
║                        Claims Dashboard Interface                          ║
╚════════════════════════════════════════════════════════════════════════════╝

┌─────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│  Claims List View:                                                          │
│  ┌────┬────────────────────────┬──────────────┬──────────┬──────────┐     │
│  │ ID │ Subject                │ Customer     │ Status   │ Priority │     │
│  ├────┼────────────────────────┼──────────────┼──────────┼──────────┤     │
│  │ 12 │ Car insurance claim    │ john@ex.com  │ assigned │ high     │ ← Ticket 12
│  │ 13 │ Health claim           │ jane@ex.com  │ regist.  │ medium   │    Response
│  │ 14 │ Property damage        │ bob@ex.com   │ in_prog  │ urgent   │
│  └────┴────────────────────────┴──────────────┴──────────┴──────────┘     │
│           ↓ (click to view)                                                 │
│                                                                              │
│  TicketResponse Objects (multiple in list):                                │
│  ├─ id, customer_id, customer_email, name, company                         │
│  ├─ subject, description                                                   │
│  ├─ status ⭐ (registered/assigned/in_progress/resolved/closed)             │
│  ├─ priority                                                               │
│  ├─ created_at, updated_at                                                │
│  └─ ... [repeats for each claim]                                          │
│                                                                              │
│  Detail View (when agent clicks claim #12):                                │
│  ┌──────────────────────────────────────────────────────────────────┐     │
│  │ Claim #12345                                                      │     │
│  │ From: john@example.com (John Doe, ABC Corp)                      │     │
│  │ Status: assigned                                                  │     │
│  │ Priority: high                                                    │     │
│  │                                                                   │     │
│  │ Subject: Car insurance claim                                      │     │
│  │ Description: My car was hit in a parking lot on May 23rd...      │     │
│  │                                                                   │     │
│  │ Submitted: 2024-05-24 12:29:38 UTC                               │     │
│  │                                                                   │     │
│  │                  [GENERATE COVERAGE RECOMMENDATION]  ← CLICK HERE│     │
│  └──────────────────────────────────────────────────────────────────┘     │
│                                    ↓                                        │
│                       Agent Clicks "Generate Draft"                         │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘

╔════════════════════════════════════════════════════════════════════════════╗
║               COVERAGE RECOMMENDATION GENERATION WORKFLOW                  ║
║                    (Triggered by Agent Click)                             ║
╚════════════════════════════════════════════════════════════════════════════╝

┌─────────────────────────────────────────────────────────────────────────────┐
│                    Step 1: GATHER CONTEXT FROM SOURCES                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────────────┐   ┌──────────────────────┐   ┌──────────────────┐ │
│  │   LangMem System     │   │    RAG System        │   │   Tool Calls     │ │
│  │   (Customer Memories)│   │  (Policy Knowledge)  │   │  (Calculations)  │ │
│  ├──────────────────────┤   ├──────────────────────┤   ├──────────────────┤ │
│  │ CustomerMemories     │   │ KnowledgeIngest      │   │ DraftToolCall[]  │ │
│  │ Response:            │   │ Response:            │   │                  │ │
│  │ ├─ customer_id       │   │ ├─ file_indexed   10 │   │ ├─ policy_lookup │ │
│  │ ├─ memories:         │   │ ├─ chunks_indexed 542│   │ │   status: ✓     │ │
│  │ │  - 2021: Car claim │   │ ├─ collection_count  │   │ │   result: Active │ │
│  │ │  - 2023: Accident  │   │ └─ 8947 total chunks │   │ │                  │ │
│  │ │  - 2024: Policy.ex │   │                      │   │ │  coverage_calc   │ │
│  │ └─ [3 hits total]    │   │ Search Results:      │   │ │   status: ✓      │ │
│  │                      │   │ - Section 5.2: Cov.  │   │ │   result: $50k   │ │
│  │ Score: 0.92, 0.87    │   │ - Clause 3.1: Deduct │   │ │                  │ │
│  │                      │   │ - Rule 7: Auto claim │   │ └──────────────────┘ │
│  │ [3 similar past      │   │ [5 hits]             │   │ [2 tool calls]       │
│  │  claims found]       │   │                      │   │                      │
│  └──────────────────────┘   └──────────────────────┘   └──────────────────┘ │
│                                    ↓                                         │
│                     Data sources collected and ready                         │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                  Step 2: PACKAGE CONTEXT FOR LLM PROMPT                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  StructuredDraftContext (Complete Context Package)                          │
│  ├─ version: 2                                                              │
│  ├─ ticket: {id: 12345, subject: "Car...", ...}                             │
│  ├─ customer: {id: 789, email: "john@...", ...}                             │
│  │                                                                          │
│  ├─ signals (DraftSignals) ← Quantitative Metrics                          │
│  │  ├─ memory_hit_count: 3      [3 similar past cases found]                │
│  │  ├─ knowledge_hit_count: 5   [5 policy sections matched]                 │
│  │  ├─ tool_call_count: 2       [2 tools executed]                          │
│  │  ├─ tool_error_count: 0      [0 tool failures]                           │
│  │  └─ knowledge_sources: ["policy_2024.pdf", "rules.pdf"]                  │
│  │                                                                          │
│  ├─ highlights (DraftHighlights) ← Human-Readable Excerpts                  │
│  │  ├─ memory: ["2021: Similar claim approved $35k",                        │
│  │  │           "Customer has clean history"]                              │
│  │  ├─ knowledge: ["Section 5.2: Full coverage applies to accidents",       │
│  │  │             "Deductible: $500"]                                      │
│  │  └─ tools: ["Policy status: Active", "Coverage: $50,000"]                │
│  │                                                                          │
│  ├─ memory_hits (List[dict]) ← LangMem Results                              │
│  │  └─ [{id: 1, date: "2021", claim_type: "accident", approved: true, ...}] │
│  │                                                                          │
│  ├─ knowledge_hits (List[dict]) ← RAG Results                               │
│  │  └─ [{doc: "policy.pdf", section: "5.2", score: 0.95, text: "..."}]     │
│  │                                                                          │
│  ├─ tool_calls (List[DraftToolCall])                                        │
│  │  ├─ {tool_name: "policy_lookup",                                         │
│  │  │   tool_call_id: "tc_001",                                             │
│  │  │   arguments: {customer_id: 789},                                      │
│  │  │   status: "success",                                                  │
│  │  │   output: {status: "active", premium: "$1200"},                       │
│  │  │   output_text: "Policy found: Active, Premium $1200/mo"}              │
│  │  └─ {tool_name: "coverage_calculator", ...}                              │
│  │                                                                          │
│  └─ errors: []  [No errors during context assembly]                         │
│                                                                              │
│  This entire structure is passed to the LLM as context for generation       │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                   Step 3: LLM GENERATES RECOMMENDATION                       │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  LLM Prompt:                                                                │
│  "Given this customer claim and context (memory, knowledge, tools),         │
│   draft a professional coverage recommendation response..."                 │
│                                                                              │
│  LLM Input:  StructuredDraftContext (from Step 2)                           │
│                                    ↓↓↓                                       │
│                      [LLM processes all context]                            │
│                                    ↓↓↓                                       │
│  LLM Output: "Based on review of your policy and similar past cases...      │
│              we can approve your claim for $35,000 coverage with a          │
│              $500 deductible. Please submit required documentation..."      │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                Step 4: CREATE DRAFT RESPONSE OBJECT                          │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  DraftResponse Created:                                                     │
│  ├─ id: 456                                                                 │
│  ├─ ticket_id: 12345                                                        │
│  ├─ content: "Based on review of your policy..."  ← AI-generated text       │
│  ├─ context_used: {complete StructuredDraftContext from Step 2}             │
│  ├─ status: "pending" ← awaiting agent review                               │
│  └─ created_at: 2024-05-24T12:30:15Z                                        │
│                                                                              │
│  Wrapped in API Response:                                                   │
│  GenerateDraftResponse:                                                     │
│  ├─ ticket_id: 12345                                                        │
│  └─ draft: {DraftResponse from above}                                       │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘

╔════════════════════════════════════════════════════════════════════════════╗
║                    AGENT REVIEW & ACTION PHASE                            ║
╚════════════════════════════════════════════════════════════════════════════╝

┌─────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│  AI Draft Display Panel:                                                    │
│  ┌──────────────────────────────────────────────────────────────────┐      │
│  │ Generated Coverage Recommendation                                 │      │
│  │                                                                   │      │
│  │ Based on review of your policy and similar past cases,           │      │
│  │ we can approve your claim for $35,000 coverage with a            │      │
│  │ $500 deductible. Please submit required documentation...         │      │
│  │                                                                   │      │
│  │                                                                   │      │
│  │ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━   │      │
│  │ WHY THIS RECOMMENDATION? (Click to expand)                        │      │
│  │ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━   │      │
│  │                                                                   │      │
│  │ Data Used:                                                       │      │
│  │ • Memory Hits: 3    [Similar past cases found]                   │      │
│  │ • Knowledge Hits: 5 [Policy sections matched]                    │      │
│  │ • Tool Calls: 2     [Policy lookup, coverage calc]               │      │
│  │ • Errors: 0         [No issues encountered]                      │      │
│  │                                                                   │      │
│  │ Key Sources:                                                     │      │
│  │ MEMORY:                                                          │      │
│  │  └─ "2021: Similar car claim - customer approved $35k"           │      │
│  │                                                                   │      │
│  │ KNOWLEDGE:                                                       │      │
│  │  ├─ Section 5.2: Full coverage applies to accidents              │      │
│  │  ├─ Clause 3.1: Standard deductible $500                        │      │
│  │  └─ Rule 7: Auto accidents covered for registered vehicles       │      │
│  │                                                                   │      │
│  │ TOOLS:                                                           │      │
│  │  ├─ Policy Status: ACTIVE                                        │      │
│  │  └─ Coverage Limit: $50,000                                      │      │
│  │                                                                   │      │
│  │ Tool Execution Details:                                          │      │
│  │  • policy_lookup: ✓ SUCCESS - Policy found                       │      │
│  │  • coverage_calculator: ✓ SUCCESS - Calculated $35k claim        │      │
│  │                                                                   │      │
│  └──────────────────────────────────────────────────────────────────┘      │
│                                    ↓                                         │
│              Agent Reviews Recommendation + All Context                      │
│                                                                              │
│  Agent Decision Panel:                                                      │
│  ┌──────────────────────────────────────────────────────────────────┐      │
│  │  [ APPROVE ]  [ REQUEST INFO ]  [ DISCARD & WRITE MANUAL ]       │      │
│  │       ✓              ?                     ✗                      │      │
│  └──────────────────────────────────────────────────────────────────┘      │
│                                                                              │
│  Case A: APPROVE                                                            │
│  └──→ DraftUpdateRequest { status: "accepted" }                             │
│      ├─ Draft marked as "accepted"                                         │
│      ├─ Response sent to customer                                          │
│      └─ Ticket status → "resolved"                                         │
│                                                                              │
│  Case B: REQUEST INFO                                                       │
│  └──→ Custom message template to customer                                   │
│      ├─ "Please provide accident photos and police report..."              │
│      ├─ Draft remains "pending"                                            │
│      └─ Ticket status → "info_requested"                                   │
│                                                                              │
│  Case C: DISCARD                                                            │
│  └──→ DraftUpdateRequest { status: "discarded" }                            │
│      ├─ AI draft deleted                                                   │
│      ├─ Agent writes custom response from scratch                          │
│      └─ Ticket remains "in_progress"                                       │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘

╔════════════════════════════════════════════════════════════════════════════╗
║                         SCHEMA DEPENDENCY TREE                            ║
╚════════════════════════════════════════════════════════════════════════════╝

TicketCreateRequest ─┬─→ Stored as ─→ TicketResponse
                    │
                    └─→ If auto_generate=true
                           ↓
                    ┌──────────────────────┐
                    │ Gather Context Phase │
                    └──────────────────────┘
                           ↓
        ┌──────────────────┴──────────────────┬──────────────────┐
        │                                     │                  │
  CustomerMemories              KnowledgeIngest          DraftToolCall[]
        Response                   Response                   (tools)
        │                           │                          │
        └──────────────────┬────────┴──────────┬───────────────┘
                           │                   │
                    ┌──────────────────────────┴──────┐
                    │  Package into Context Structure  │
                    └──────────────────────────────────┘
                           ↓
                  DraftSignals (quantitative)
                  DraftHighlights (excerpts)
                           ↓
                  StructuredDraftContext
                  (complete context package)
                           ↓
                  Pass to LLM for generation
                           ↓
                  DraftResponse (with content + context)
                           ↓
                  Wrapped in GenerateDraftResponse
                           ↓
                  ┌──────────────────────┐
                  │ Agent Review + Action │
                  └──────────────────────┘
                           ↓
                  DraftUpdateRequest
                  (approve/discard/request_info)
```

---

## Key Design Patterns

### Pattern 1: Request → Validation → Response
```
TicketCreateRequest (API input)
         ↓
    Pydantic validates (email, lengths, literals)
         ↓
   Store in database
         ↓
   TicketResponse (API output)
```

### Pattern 2: Multi-Source Context Assembly
```
LangMem Results + RAG Results + Tool Results
         ↓
   Package into intermediate structures
   (DraftSignals, DraftHighlights, DraftToolCall)
         ↓
   Combine into StructuredDraftContext
         ↓
   Pass to LLM
```

### Pattern 3: Transparent AI Reasoning
```
DraftResponse includes:
  - content (what AI said)
  - context_used (why it said that)
    - signals (how many sources)
    - highlights (key excerpts)
    - tool_calls (what tools did)
    - memory_hits (similar cases)
    - knowledge_hits (policy matches)
```

### Pattern 4: Agent Decision Point
```
DraftResponse (pending)
         ↓
   Agent reviews content & context
         ↓
   Agent takes action via DraftUpdateRequest
         ↓
   One of three outcomes:
   - accepted (send to customer)
   - discarded (write manually)
   - pending (await more info)
```

---

**For detailed explanations, see:**
- `SCHEMA_GUIDE.md` - Complete documentation of each schema
- `SCHEMA_QUICK_REFERENCE.md` - Quick lookup and examples
