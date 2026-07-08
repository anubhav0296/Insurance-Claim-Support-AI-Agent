"""
Tickets Repository - Insurance Claim Ticket Data Access Layer

This repository handles all database operations for insurance claim tickets.
Tickets represent insurance claims submitted by customers and are the central
entity in the claim management system.
"""

from __future__ import annotations

import sqlite3
from typing import Any

from customer_support_agent.repositories.sqlite.base import connect, row_to_dict


class TicketRepository:
    """
    Data access object for insurance claim ticket records.
    
    Tickets are claims submitted by customers. Each ticket:
    - Belongs to a single customer
    - Has a status (open, assigned, in_progress, resolved, closed)
    - Has a priority level (low, medium, high, urgent)
    - Has automatic timestamp tracking (created_at, updated_at)
    """
    
    def create(
        self,
        customer_id: int,
        subject: str,
        description: str,
        priority: str = "medium",
        status: str = "open",
    ) -> dict[str, Any]:
        """
        Create a new insurance claim ticket.
        
        Creates a new ticket record in the database and returns the created record
        with all fields populated including auto-generated timestamps and ID.
        
        Args:
            customer_id (int): ID of the customer submitting the claim
            subject (str): Brief title/summary of the claim
            description (str): Detailed description of the claim
            priority (str): Urgency level (default: "medium")
                           Options: "low", "medium", "high", "urgent"
            status (str): Current claim status (default: "open")
                         Options: "open", "assigned", "in_progress", "resolved", "closed"
            
        Returns:
            dict[str, Any]: Created ticket record with id, customer_id, subject,
                           description, priority, status, created_at, updated_at
        """
        with connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO tickets (customer_id, subject, description, priority, status)
                VALUES (?, ?, ?, ?, ?)
                """,
                (customer_id, subject, description, priority, status),
            )
            ticket_id = cursor.lastrowid
            row = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
            return row_to_dict(row) or {}

    def list(self, limit: int = 100) -> list[dict[str, Any]]:
        """
        Retrieve a list of all tickets with customer information.
        
        Returns tickets ordered by creation date (newest first) joined with
        customer details for display in the agent dashboard.
        
        Args:
            limit (int): Maximum number of tickets to return (default: 100)
            
        Returns:
            list[dict[str, Any]]: List of ticket records with customer details
                                 Columns: ticket.*, customer_email, customer_name, customer_company
        """
        with connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    t.*,
                    c.email AS customer_email,
                    c.name AS customer_name,
                    c.company AS customer_company
                FROM tickets t
                JOIN customers c ON c.id = t.customer_id
                ORDER BY t.created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]

    def get_by_id(self, ticket_id: int) -> dict[str, Any] | None:
        """
        Retrieve a single ticket by ID with customer information.
        
        Used when displaying a specific claim for an agent to review.
        Includes all customer details (email, name, company) for context.
        
        Args:
            ticket_id (int): The unique ticket ID
            
        Returns:
            dict[str, Any] | None: Ticket record with customer details or None if not found
        """
        with connect() as conn:
            row = conn.execute(
                """
                SELECT
                    t.*,
                    c.email AS customer_email,
                    c.name AS customer_name,
                    c.company AS customer_company
                FROM tickets t
                JOIN customers c ON c.id = t.customer_id
                WHERE t.id = ?
                """,
                (ticket_id,),
            ).fetchone()
            return row_to_dict(row)
    
    def set_status(self, ticket_id: int, status: str) -> dict[str, Any] | None:
        """
        Update the status of a ticket.
        
        Changes a ticket's status (e.g., from "open" to "in_progress" to "resolved").
        The database trigger automatically updates the updated_at timestamp.
        
        Args:
            ticket_id (int): The unique ticket ID
            status (str): New status value
                         Options: "open", "assigned", "in_progress", "resolved", "closed"
            
        Returns:
            dict[str, Any] | None: Updated ticket record or None if ticket not found
        """
        with connect() as conn:
            conn.execute("UPDATE tickets SET status = ? WHERE id = ?", (status, ticket_id))
            row = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
            return row_to_dict(row)

    def count_open_for_customer(self, customer_email: str) -> int:
        """
        Count the number of open (unresolved) claims for a customer.
        
        Used to determine if a customer has pending claims, which may affect
        how the system responds to new claims from the same customer.
        
        Args:
            customer_email (str): The customer's email address
            
        Returns:
            int: Number of open tickets for this customer (0 if none)
        """
        with connect() as conn:
            row = conn.execute(
                """
                SELECT COUNT(*) AS open_count
                FROM tickets t
                JOIN customers c ON c.id = t.customer_id
                WHERE c.email = ? AND t.status = 'open'
                """,
                (customer_email,),
            ).fetchone()
            return int(row["open_count"]) if row else 0