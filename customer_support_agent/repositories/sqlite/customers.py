"""
Customers Repository - Customer Data Access Layer

This repository handles all customer-related database operations.
Customers are user profiles representing individuals submitting insurance claims.
"""

from __future__ import annotations

import sqlite3
from typing import Any

from customer_support_agent.repositories.sqlite.base import connect, row_to_dict


class CustomersRepository:
    """
    Data access object for customer records.
    
    Provides CRUD operations for customer profiles. Customers can be created,
    retrieved by ID or email, and updated with additional information as it
    becomes available.
    """

    def create_or_get(
        self,
        email: str,
        name: str | None = None,
        company: str | None = None, ) -> dict[str, Any]:
        """
        Get an existing customer by email, or create a new one if not found.
        
        This operation is idempotent - calling it multiple times with the same
        email returns the same customer record. If the customer already exists,
        it may update the name/company fields if they were previously empty.
        
        LOGIC:
        1. Query database for customer with given email
        2. If found: optionally fill in missing name/company fields, return customer
        3. If not found: create new customer record with provided details, return customer
        
        Args:
            email (str): Customer's email address (used as unique identifier)
            name (str | None): Customer's full name (optional, may be added later)
            company (str | None): Customer's company affiliation (optional)
            
        Returns:
            dict[str, Any]: Customer record with keys: id, email, name, company, created_at
        """
        
        with connect() as conn:
            row = conn.execute("Select * from customers where email = ?", (email,)).fetchone()

            if row:
                updates: list[str] = []
                values: list[Any] = []
                if name and not row["name"]:
                    updates.append("name = ?")
                    values.append(name)
                if company and not row["company"]:
                    updates.append("company = ?")
                    values.append(company)
                if updates:
                    values.append(email)
                    conn.execute(f"UPDATE customers SET {', '.join(updates)} WHERE email = ?", values)
                refreshed = conn.execute("Select * FROM customers WHERE email = ?", (email,)).fetchone()
                return row_to_dict(refreshed) or {}
            
            conn.execute(
                "INSERT INTO customers (email, name, company) VALUES (?, ?, ?)",
                (email, name, company)
            )

            created = conn.execute("SELECT * FROM customers WHERE email = ?", (email,)).fetchone()
            return row_to_dict(created) or {}
    
    def get_by_id(self, customer_id: int) -> dict[str, Any] | None:
        """
        Retrieve a customer record by their unique ID.
        
        Used to fetch complete customer information when you have the customer_id
        (e.g., from a ticket record).
        
        Args:
            customer_id (int): The unique customer ID
            
        Returns:
            dict[str, Any] | None: Customer record or None if not found
        """
        with connect() as conn:
            row = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
            return row_to_dict(row)

    def get_by_email(self, email: str) -> dict[str, Any] | None:
        """
        Retrieve a customer record by their email address.
        
        Email is a unique constraint in the database, so this returns at most
        one customer or None.
        
        Args:
            email (str): The customer's email address
            
        Returns:
            dict[str, Any] | None: Customer record or None if not found
        """
        with connect() as conn:
            row = conn.execute("SELECT * FROM customers WHERE email = ?", (email,)).fetchone()
            return row_to_dict(row)

