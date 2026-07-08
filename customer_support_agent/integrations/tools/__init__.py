"""
Tools Module - LLM-Callable Support Utilities for Draft Generation

This module provides utility functions that the LLM can call during draft generation
to gather customer data, look up policies, perform calculations, and verify eligibility.
All tool results are included in the draft context for agent review and decision-making.

TOOL CATEGORIES:

Customer Tools:
  - lookup_customer_plan: Retrieve customer subscription tier and SLA hours
  - lookup_open_ticket_load: Get open ticket count and customer load band
  - Returns plan-specific handling recommendations

Verification Tools:
  - verify_customer: Check if customer record exists
  - verify_claim_eligibility: Validate claim against policy coverage

Utility Functions:
  - _stable_bucket(email, size): Hash email for consistent customer segmentation
  - _json(payload): Serialize tool results to JSON format
  - _load_band(open_count): Classify customer load (Light/Moderate/Heavy)

HOW IT WORKS:

1. LLM reads claim details and determines what information is needed
2. LLM calls relevant tools with customer/claim parameters
3. Tools query database and return structured JSON results
4. Tool results are tracked with success status and recommendations
5. LLM incorporates results into draft response
6. Agent sees tool outputs in "Context Highlights" section

EXAMPLE:
  Claim: "I need to claim $5000 for damaged equipment"
  
  LLM calls: lookup_open_ticket_load("customer@example.com")
  Result: {"open_tickets": 2, "load_band": "moderate"}
  
  LLM calls: lookup_customer_plan("customer@example.com")  
  Result: {"plan_tier": "pro", "sla_hours": 8}
  
  LLM generates draft:
  "Your account is on Pro plan with 8-hour SLA. You have 2 ongoing claims.
   For your $5000 equipment claim, we'll need documentation..."

USAGE:
```python
from customer_support_agent.integrations.tools import get_support_tools
tools = get_support_tools()
llm_with_tools = llm.bind_tools(tools)
```

TOOL RESULT STRUCTURE:
All tools return JSON with: tool name, customer email, summary, details, recommended_action
This ensures consistent interface for LLM and agent review.
"""

from customer_support_agent.integrations.tools.support_tools import (
    get_support_tools,
    lookup_customer_plan,
    lookup_open_ticket_load,
)

__all__ = [
    "lookup_customer_plan",
    "lookup_open_ticket_load",
    "get_support_tools",
]

