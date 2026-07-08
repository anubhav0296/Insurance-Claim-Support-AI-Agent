"""
API Module - REST API Endpoints

This module contains FastAPI route definitions for all REST API endpoints.
These endpoints provide the interface between the frontend (customer portal, agent dashboard)
and backend business logic.

API STRUCTURE:
The API is organized by resource domain with separate route files:

1. Claims/Tickets API:
   - POST /tickets: Submit a new claim
   - GET /tickets: List all claims (agent dashboard)
   - GET /tickets/{id}: Get single claim details
   - PATCH /tickets/{id}/status: Update claim status

2. Drafts API:
   - POST /tickets/{id}/generate-draft: Generate AI recommendation
   - GET /drafts/{id}: Get draft details
   - PUT /drafts/{id}: Update/edit draft
   - POST /drafts/{id}/approve: Approve and send to customer
   - POST /drafts/{id}/discard: Reject draft and start over

3. Customers API:
   - GET /customers/{id}: Get customer details
   - GET /customers/{email}: Get customer by email
   - GET /customers/{id}/memories: Get customer history
   - POST /customers/{id}/memories/search: Search customer memories

4. Knowledge Base API:
   - POST /knowledge/ingest: Upload and index policy documents
   - GET /knowledge/search: Search policy database
   - GET /knowledge/stats: Get knowledge base statistics

5. Health & Status:
   - GET /health: Health check endpoint
   - GET /status: System status and stats

AUTHENTICATION:
(To be implemented) - Currently endpoints are open for development

ERROR HANDLING:
All endpoints follow consistent error response format:
    {
        "error": "Error message",
        "code": "ERROR_CODE",
        "details": {...}
    }

TYPICAL API FLOW:
1. Customer submits claim via POST /tickets
2. System creates ticket and optionally auto-generates draft
3. Agent sees claim in GET /tickets dashboard
4. Agent clicks claim, views draft via GET /drafts/{id}
5. Agent approves via POST /drafts/{id}/approve
6. Draft sent to customer

FRONTEND INTEGRATION:
The API is designed for use by:
- Customer Portal: Allow customers to submit claims and track status
- Agent Dashboard: Display claims, review auto-generated drafts, manage responses
- Admin Panel: Manage knowledge base, view system statistics
"""
from customer_support_agent.api.routers.drafts import router as drafts_router
from customer_support_agent.api.routers.health import router as health_router
from customer_support_agent.api.routers.knowledge import router as knowledge_router
from customer_support_agent.api.routers.memory import router as memory_router
from customer_support_agent.api.routers.tickets import router as tickets_router

__all__ = [
    "health_router",
    "tickets_router",
    "drafts_router",
    "knowledge_router",
    "memory_router",
]
