"""
Support Tools Module - LLM-Callable Utility Functions

Provides utility functions for insurance claim processing. These tools are callable by the LLM
during draft generation for data retrieval and calculations.

Key Utilities:
- _stable_bucket: Hash-based customer segmentation using email
- _json: JSON serialization for tool outputs
- _load_band: Classify customer claim volume into load categories

Main Tools:
- lookup_customer_plan: Retrieve customer subscription tier and SLA details
- lookup_open_ticket_load: Get customer's open ticket count and load classification
"""

from __future__ import annotations

import sqlite3
import hashlib
import json
from typing import Any

from langchain_core.tools import tool

from customer_support_agent.repositories.sqlite.customers import CustomersRepository
from customer_support_agent.repositories.sqlite.tickets import TicketRepository


def _stable_bucket(email: str, size: int) -> int:
    """
    Hash email to deterministic bucket index using SHA-256.
    
    Used for consistent customer segmentation. Same email always maps to same bucket,
    enabling load balancing and tier assignment across support teams.
    
    Args:
        email (str): Customer email address to hash
        size (int): Total number of buckets (e.g., plan tiers)
        
    Returns:
        int: Bucket index in range [0, size-1] for consistent assignment
    """
    digest = hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()
    return int(digest, 16) % size


def _json(payload: dict[str, Any]) -> str:
    """Serialize dictionary to JSON string, so that LLM can take that JSON input"""
    return json.dumps(payload)


def _load_band(open_count: int) -> str:
    """
    Categorize customer claim volume into load bands.
    
    Used to determine support priority and handling approach. Light load customers
    get standard handling, while heavy load customers may need escalation or priority attention.
    
    Args:
        open_count (int): Number of open tickets for customer
        
    Returns:
        str: Load classification - "Light" (0-1 claims), "moderate" (2-3 claims), or "heavy" (4+ claims)
    """
    if open_count <= 1:
        return "Light"
    if open_count <= 3:
        return "moderate"
    return "heavy"



@tool
def lookup_customer_plan(customer_email: str) -> str:
    """Return structured subscription and SLA details for a customer email."""
    plans = [
        {"plan_tier": "free", "sla_hours": 48, "priority_queue": False},
        {"plan_tier": "starter", "sla_hours": 24, "priority_queue": False},
        {"plan_tier": "pro", "sla_hours": 8, "priority_queue": True},
        {"plan_tier": "enterprise", "sla_hours": 1, "priority_queue": True},
    ]
    plan = plans[_stable_bucket(customer_email, len(plans))]
    summary = (
        f"{customer_email} is on the {plan['plan_tier']} plan with "
        f"{plan['sla_hours']}h SLA."
    )
    return _json(
        {
            "tool": "lookup_customer_plan",
            "customer_email": customer_email,
            "summary": summary,
            "details": plan,
            "recommended_action": (
                "Use priority handling." if plan["priority_queue"] else "Use standard handling."
            ),
        }
    )

@tool
def lookup_open_ticket_load(customer_email: str) -> str:
    """Return open ticket count and load band for a customer email."""
    customers_repo = CustomersRepository()
    tickets_repo = TicketRepository()

    customer = customers_repo.get_by_email(customer_email)
    if not customer:
        return _json(
            {
                "tool": "lookup_open_ticket_load",
                "customer_email": customer_email,
                "summary": f"No customer record found for {customer_email}.",
                "details": {
                    "customer_found": False,
                    "open_tickets": None,
                    "load_band": "unknown",
                },
                "recommended_action": "Ask agent to verify customer email before promising SLA.",
            }
        )

    open_count = tickets_repo.count_open_for_customer(customer_email)
    return _json(
        {
            "tool": "lookup_open_ticket_load",
            "customer_email": customer_email,
            "summary": f"Customer {customer_email} has {open_count} open ticket(s).",
            "details": {
                "customer_found": True,
                "open_tickets": open_count,
                "load_band": _load_band(open_count),
            },
            "recommended_action": (
                "Acknowledge multiple ongoing issues." if open_count > 1 else "Handle as isolated incident."
            ),
        }
    )

def get_support_tools() -> list:
    return [lookup_customer_plan, lookup_open_ticket_load]


