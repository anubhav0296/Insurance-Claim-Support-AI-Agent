# Database Connection and Initialization Utilities

from __future__ import annotations

import sqlite3
from typing import Any

from customer_support_agent.core.settings import ensure_directories, get_settings


def connect() -> sqlite3.Connection:
    """
    Establish a SQLite database connection with proper configuration.
    
    This function:
    1. Retrieves settings from the singleton configuration
    2. Ensures all required directories exist
    3. Connects to the SQLite database
    4. Configures row factory to return Row objects (dict-like interface)
    5. Enables foreign key constraints for data integrity
    
    The connection is configured to:
    - Use sqlite3.Row for dict-like row access (column names as keys)
    - Enforce foreign key constraints (prevent orphaned records)
    - Allow multi-threaded access (check_same_thread=False)
    
    Returns:
        sqlite3.Connection: A configured SQLite database connection
    """
    settings = get_settings()
    ensure_directories(settings)

    conn = sqlite3.connect(str(settings.db_file), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    """
    Convert a sqlite3.Row object to a Python dictionary.
    
    sqlite3.Row objects are tuple-like but with column name access.
    This utility converts them to plain dictionaries for easier JSON serialization
    and manipulation throughout the application.
    
    Args:
        row (sqlite3.Row | None): A sqlite3.Row object from a query result, or None
        
    Returns:
        dict[str, Any] | None: Dictionary with column names as keys and values,
                               or None if input row was None
    """
    if row is None:
        return None
    return dict(row)


def init_db() -> None:
    """
    Initialize the SQLite database schema.
    
    Creates all required tables and triggers for the claim support system:
    
    TABLES:
    1. customers: Stores customer information
       - id: Auto-incrementing primary key
       - email: Unique customer email (constraint: UNIQUE NOT NULL)
       - name: Optional customer name
       - company: Optional company affiliation
       - created_at: Auto-generated timestamp
    
    2. tickets: Stores insurance claim tickets
       - id: Auto-incrementing primary key
       - customer_id: Foreign key to customers.id
       - subject: Claim title/subject
       - description: Full claim description
       - status: Claim status (open, assigned, in_progress, resolved, closed)
       - priority: Claim priority (low, medium, high, urgent)
       - created_at: Auto-generated timestamp
       - updated_at: Auto-generated timestamp (initially same as created_at)
    
    3. drafts: Stores AI-generated draft responses to tickets
       - id: Auto-incrementing primary key
       - ticket_id: Foreign key to tickets.id (cascade delete)
       - content: The AI-generated response text
       - context_used: JSON string containing context used (memory, knowledge, tools)
       - status: Draft status (pending=under review, accepted=approved, discarded=rejected)
       - created_at: Auto-generated timestamp
    
    TRIGGERS:
    - tickets_updated_at_trigger: Automatically sets tickets.updated_at to CURRENT_TIMESTAMP
      when a ticket is updated. Ensures the updated_at field is always accurate without
      requiring explicit updates in application code.
    
    Safety:
    - Uses CREATE TABLE IF NOT EXISTS (idempotent - safe to call multiple times)
    - Enables FOREIGN_KEYS pragma to enforce referential integrity
    """
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                name TEXT,
                company TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER REFERENCES customers(id),
                subject TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT DEFAULT 'open',
                priority TEXT DEFAULT 'medium',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS drafts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id INTEGER REFERENCES tickets(id),
                content TEXT NOT NULL,
                context_used TEXT,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TRIGGER IF NOT EXISTS tickets_updated_at_trigger
            AFTER UPDATE ON tickets
            FOR EACH ROW
            BEGIN
                UPDATE tickets
                SET updated_at = CURRENT_TIMESTAMP
                WHERE id = OLD.id;
            END;

            """ 
        )



