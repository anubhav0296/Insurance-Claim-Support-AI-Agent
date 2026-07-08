"""
SQLite Repository Module - Data Access Layer Implementation

This module provides SQLite-based repository implementations for all database operations.
Repositories are data access objects that abstract database queries and provide a clean
interface for CRUD operations on core entities.

EXPORTED COMPONENTS:
- connect(): Establishes SQLite connections with proper configuration
- row_to_dict(): Converts sqlite3.Row objects to dictionaries
- init_db(): Initializes database schema with tables and triggers
- CustomersRepository: CRUD for customer records
- TicketRepository: CRUD for claim tickets
- DraftsRepository: CRUD for AI-generated draft responses

USAGE PATTERN:
repositories are instantiated and used by service layer:
    
    customers_repo = CustomersRepository()
    ticket_repo = TicketRepository()
    drafts_repo = DraftsRepository()
    
    # Create new customer
    customer = customers_repo.create_or_get(email="user@example.com", name="John")
    
    # Create new ticket
    ticket = ticket_repo.create(
        customer_id=customer["id"],
        subject="Claim Title",
        description="Claim details"
    )
    
    # Create draft response
    draft = drafts_repo.create(
        ticket_id=ticket["id"],
        content="AI-generated response",
        context_used='{"memory_hits": 5}'
    )

DATABASE STRUCTURE:
- customers: User profiles and contact information
- tickets: Insurance claims with metadata and status
- drafts: AI-generated responses with context tracking
- tickets_updated_at_trigger: Automatic timestamp updates
"""

from customer_support_agent.repositories.sqlite.base import connect, init_db, row_to_dict
from customer_support_agent.repositories.sqlite.customers import CustomersRepository
from customer_support_agent.repositories.sqlite.drafts import DraftsRepository
from customer_support_agent.repositories.sqlite.tickets import TicketRepository

__all__ = [
    "connect",
    "init_db",
    "row_to_dict",
    "CustomersRepository",
    "TicketRepository",
    "DraftsRepository",
]
