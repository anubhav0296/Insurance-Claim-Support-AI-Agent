"""
Data Access Layer - SQLite Repository Implementation

This module provides repository classes (data access objects) for all database operations.
Repositories abstract away SQL details and provide a clean interface for CRUD operations.

REPOSITORY CLASSES:
- CustomersRepository: Create/retrieve customer records
- TicketRepository: Create/retrieve/list insurance claim tickets
- DraftsRepository: Create/retrieve/update AI-generated draft responses

KEY UTILITIES:
- connect(): Establishes SQLite connections with proper configuration
- row_to_dict(): Converts sqlite3.Row objects to Python dictionaries
- init_db(): Initializes database schema with all required tables and triggers

DATABASE SCHEMA:
- customers: User profiles and contact information
- tickets: Insurance claims with metadata
- drafts: AI-generated responses to tickets
- tickets_updated_at_trigger: Auto-updates ticket modified timestamp

The repositories use context managers (with connect() as conn:) for safe database
connections with automatic cleanup.
"""
