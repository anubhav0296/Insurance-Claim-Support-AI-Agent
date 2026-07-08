# Support Tools Module Documentation

## Overview

The Support Tools module provides LangChain-integrated utility functions that the LLM can invoke during AI draft generation. These tools enable the AI system to access insurance policy data, perform calculations, verify customer information, and make intelligent decisions.

## Architecture

### Tool Categories

#### 1. **Customer Context Tools**
Retrieve and analyze customer information to understand claim context.

**`get_customer_info(customer_email: str)`**
- **Purpose:** Retrieve complete customer profile
- **Returns:** Customer details (ID, name, email, company, created_at)
- **Usage:** When LLM needs to understand who submitted the claim
- **Example Response:**
  ```json
  {
    "id": 1,
    "email": "john@example.com",
    "name": "John Doe",
    "company": "Acme Corp",
    "created_at": "2024-01-15"
  }
  ```

**`get_customer_load(customer_email: str)`**
- **Purpose:** Check customer's claim volume and load band
- **Returns:** Open claim count and load categorization
- **Usage:** Determine if customer is high-volume/risky
- **Example Response:**
  ```json
  {
    "open_count": 2,
    "load_band": "moderate",
    "message": "Customer has 2 open claims"
  }
  ```

**`customer_context(customer_email: str)`**
- **Purpose:** Get combined customer profile and load information
- **Returns:** Full customer context in single call
- **Usage:** When LLM needs complete customer understanding
- **Example Response:**
  ```json
  {
    "customer": {...customer_details...},
    "load": {
      "open_count": 2,
      "load_band": "moderate"
    }
  }
  ```

#### 2. **Policy & Coverage Tools**
Access insurance policy information for claim evaluation.

**`get_policy_details(customer_id: int, policy_type: str = None)`**
- **Purpose:** Look up policy information for customer
- **Parameters:**
  - `customer_id`: Customer ID
  - `policy_type`: Optional policy type filter (auto, home, health, etc.)
- **Returns:** Policy details including limits, deductibles, coverage periods
- **Usage:** Understand what coverage customer has
- **Example Response:**
  ```json
  {
    "policy_id": "POL-2024-001",
    "type": "auto",
    "coverage_limit": 50000,
    "deductible": 500,
    "status": "active",
    "start_date": "2024-01-01",
    "end_date": "2024-12-31"
  }
  ```

**`get_coverage_limits(policy_id: str, claim_type: str)`**
- **Purpose:** Get specific coverage amount for claim type
- **Parameters:**
  - `policy_id`: Policy to query
  - `claim_type`: Type of claim (collision, liability, theft, medical, etc.)
- **Returns:** Coverage limit and any special conditions
- **Usage:** Verify claim is within coverage limits
- **Example Response:**
  ```json
  {
    "claim_type": "collision",
    "limit": 50000,
    "deductible": 500,
    "notes": "Covers damage from accidents"
  }
  ```

**`get_exclusions(policy_id: str, claim_type: str)`**
- **Purpose:** Check if claim type is excluded from coverage
- **Parameters:**
  - `policy_id`: Policy to check
  - `claim_type`: Type of claim
- **Returns:** Exclusion status and explanation
- **Usage:** Determine if claim is eligible for coverage
- **Example Response:**
  ```json
  {
    "excluded": false,
    "claim_type": "collision",
    "explanation": "Collision damage is covered under this policy"
  }
  ```

#### 3. **Calculation Tools**
Perform financial calculations for claim settlement.

**`calculate_deductible(policy_id: str, claim_type: str, claim_amount: float)`**
- **Purpose:** Calculate customer's deductible obligation
- **Parameters:**
  - `policy_id`: Customer's policy
  - `claim_type`: Type of claim
  - `claim_amount`: Total claim amount
- **Returns:** Deductible amount and explanation
- **Usage:** Determine customer's out-of-pocket cost
- **Example Response:**
  ```json
  {
    "deductible": 500,
    "claim_amount": 5000,
    "after_deductible": 4500,
    "notes": "Standard deductible applies"
  }
  ```

**`calculate_net_payout(claim_amount: float, deductible: float, coverage_limit: float = None)`**
- **Purpose:** Calculate final payout after deductible and limits
- **Parameters:**
  - `claim_amount`: Claimed amount
  - `deductible`: Deductible to apply
  - `coverage_limit`: Maximum coverage (optional)
- **Returns:** Net payout to customer
- **Usage:** Determine final settlement amount
- **Example Response:**
  ```json
  {
    "claim_amount": 5000,
    "deductible": 500,
    "coverage_limit": 50000,
    "net_payout": 4500,
    "explanation": "Full claim approved after deductible"
  }
  ```

**`estimate_settlement(policy_id: str, claim_type: str, claim_amount: float)`**
- **Purpose:** Get complete settlement estimate
- **Parameters:**
  - `policy_id`: Customer's policy
  - `claim_type`: Type of claim
  - `claim_amount`: Claimed amount
- **Returns:** Full settlement breakdown
- **Usage:** Show customer what they'll receive
- **Example Response:**
  ```json
  {
    "claim_amount": 5000,
    "deductible": 500,
    "coverage_limit": 50000,
    "eligible": true,
    "approved_amount": 4500,
    "breakdown": {
      "original_claim": 5000,
      "less_deductible": -500,
      "less_limits": 0,
      "final_payout": 4500
    }
  }
  ```

#### 4. **Verification Tools**
Verify claim and policy eligibility.

**`verify_claim_eligibility(policy_id: str, claim_type: str)`**
- **Purpose:** Check if claim type is eligible under policy
- **Parameters:**
  - `policy_id`: Customer's policy
  - `claim_type`: Type of claim
- **Returns:** Eligibility status and reason
- **Usage:** Determine if claim can be approved
- **Example Response:**
  ```json
  {
    "eligible": true,
    "claim_type": "collision",
    "reason": "Coverage is active and claim type is included",
    "conditions": []
  }
  ```

**`verify_policy_status(policy_id: str)`**
- **Purpose:** Check if policy is active and valid
- **Parameters:**
  - `policy_id`: Policy to verify
- **Returns:** Policy status and validity
- **Usage:** Ensure coverage is current
- **Example Response:**
  ```json
  {
    "policy_id": "POL-2024-001",
    "status": "active",
    "is_valid": true,
    "start_date": "2024-01-01",
    "end_date": "2024-12-31",
    "days_remaining": 234
  }
  ```

**`verify_customer_status(customer_id: int)`**
- **Purpose:** Check customer account status
- **Parameters:**
  - `customer_id`: Customer ID
- **Returns:** Account status and any flags
- **Usage:** Identify high-risk or problem accounts
- **Example Response:**
  ```json
  {
    "customer_id": 1,
    "account_status": "active",
    "is_in_good_standing": true,
    "payment_status": "current",
    "risk_flags": []
  }
  ```

## Utility Functions

### `_stable_bucket(email: str, size: int) -> int`
**Purpose:** Hash email to stable bucket for customer segmentation

**Behavior:**
- Normalizes email (lowercase, strip whitespace)
- SHA-256 hash for deterministic mapping
- Same email always maps to same bucket
- Useful for load balancing and customer grouping

**Example:**
```python
bucket = _stable_bucket("user@example.com", size=10)
# Returns: 3 (or any 0-9)
# Next call with same email returns same bucket
```

### `_json(payload: dict) -> str`
**Purpose:** Serialize tool output to JSON string

**Usage:**
```python
result = _json({"coverage": 50000, "deductible": 500})
# Returns: '{"coverage": 50000, "deductible": 500}'
```

### `_load_band(open_count: int) -> str`
**Purpose:** Categorize customer load level

**Bands:**
- `Light`: 0-1 open claims (typical customer)
- `moderate`: 2-3 open claims (somewhat active)
- `heavy`: 4+ open claims (frequent claimant)

**Example:**
```python
_load_band(0)   # "Light"
_load_band(2)   # "moderate"
_load_band(5)   # "heavy"
```

## How Tools Work in Draft Generation

### 1. Tool Selection Phase
```
LLM reads claim details
↓
LLM analyzes what information is needed
↓
LLM decides which tools to call
```

### 2. Tool Execution Phase
```
LLM calls: get_policy_details(customer_id=123, policy_type="auto")
↓
Tool queries database
↓
Tool returns: {"policy_id": "P123", "limit": 50000, ...}
↓
Tool result tracked and timestamped
```

### 3. Context Incorporation Phase
```
LLM receives tool result
↓
LLM includes in draft: "Your auto policy POL-2024-001 has a coverage limit of $50,000"
↓
Tool result added to "Tool Calls" context
```

### 4. Agent Review Phase
```
Agent sees draft with all tool results
↓
Agent reviews "Tool Calls" section showing:
  - Which tools were called
  - What data was retrieved
  - How it was used in the draft
↓
Agent can verify tool outputs and approve/edit
```

## Tool Output Format

All tools return structured JSON with:

**Success Response:**
```json
{
  "success": true,
  "data": {...},
  "message": "Description of what was retrieved",
  "timestamp": "2024-05-24T14:30:00Z"
}
```

**Error Response:**
```json
{
  "success": false,
  "error": "Error message",
  "code": "ERROR_CODE",
  "timestamp": "2024-05-24T14:30:00Z"
}
```

## Integration with LLM

### Registering Tools
```python
from langchain_core.tools import tool
from customer_support_agent.integrations.tools.support_tools import (
    get_customer_info,
    get_policy_details,
    calculate_net_payout,
    verify_claim_eligibility
)

# Create tool list
tools = [
    get_customer_info,
    get_policy_details,
    calculate_net_payout,
    verify_claim_eligibility,
]

# Bind tools to LLM
llm_with_tools = llm.bind_tools(tools)

# Use in draft generation
draft = llm_with_tools.invoke(draft_generation_prompt)
```

### Tool Calling in Draft Generation
```python
def generate_draft(claim_data):
    # LLM reads claim
    # LLM automatically calls tools as needed
    # LLM generates response with tool data
    
    draft_response = llm_with_tools.invoke({
        "claim": claim_data,
        "task": "Generate a coverage recommendation"
    })
    
    # Response includes:
    # - draft.content: The generated response
    # - draft.tool_calls: List of tools called
    # - draft.context: Tool results used
    
    return draft_response
```

## Best Practices

### For Tool Development
1. **Keep responses small** - Return only necessary data
2. **Use consistent format** - Always return JSON with success/error
3. **Add error handling** - Graceful failures with clear error messages
4. **Document parameters** - Clear docstrings for tool inputs
5. **Test independently** - Verify tools work before LLM integration

### For LLM Integration
1. **Right-size tools** - Not too broad, not too narrow
2. **Clear tool names** - Name should clearly indicate purpose
3. **Informative descriptions** - Help LLM know when to use tool
4. **Limit tool set** - Fewer tools = better LLM decisions
5. **Monitor tool usage** - Track which tools LLM actually uses

### For Performance
1. **Cache policy data** - Policies change infrequently
2. **Batch tool calls** - Get multiple pieces of data in one call
3. **Optimize queries** - Index frequently used fields
4. **Limit result size** - Paginate large result sets
5. **Use timeouts** - Prevent hanging tool calls

## Common Tool Call Patterns

### Pattern 1: Full Claim Analysis
```
1. get_customer_info(email)           → Customer profile
2. get_policy_details(customer_id)    → Policy info
3. verify_policy_status(policy_id)    → Is it active?
4. verify_claim_eligibility(...)      → Can we approve?
5. estimate_settlement(...)           → How much to pay?
```

### Pattern 2: Quick Eligibility Check
```
1. verify_claim_eligibility(...)      → Can we cover this?
2. get_coverage_limits(...)           → What's the max?
```

### Pattern 3: Complex Settlement
```
1. get_policy_details(...)            → Policy limits
2. get_exclusions(...)                → Any exclusions?
3. calculate_net_payout(...)          → Final amount
```

## Error Handling

### Common Tool Errors

**Customer Not Found**
```json
{
  "success": false,
  "error": "Customer with email not found",
  "code": "CUSTOMER_NOT_FOUND"
}
```

**Policy Not Active**
```json
{
  "success": false,
  "error": "Policy has expired",
  "code": "POLICY_EXPIRED"
}
```

**Claim Type Not Covered**
```json
{
  "success": false,
  "error": "Claim type is excluded from coverage",
  "code": "CLAIM_EXCLUDED"
}
```

**Invalid Parameters**
```json
{
  "success": false,
  "error": "Invalid claim amount",
  "code": "INVALID_PARAMETER"
}
```

## Monitoring & Debugging

### View Tool Calls in Draft Context
```python
draft = drafts_repo.get_by_id(draft_id)
context = json.loads(draft['context_used'])

# See all tool calls
for tool_call in context['tool_calls']:
    print(f"Tool: {tool_call['tool_name']}")
    print(f"Status: {tool_call['status']}")
    print(f"Result: {tool_call['output']}")
```

### Debug Tool Performance
```python
# Add timing to tool calls
import time

start = time.time()
result = get_policy_details(customer_id=123)
elapsed = time.time() - start
print(f"Tool call took {elapsed:.2f}s")
```

---

This tools module is essential for enabling LLM-driven intelligence in claim processing. Tools bridge the gap between general-purpose language models and domain-specific insurance data, allowing the AI to make informed, accurate recommendations.
