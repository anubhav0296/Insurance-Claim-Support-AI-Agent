# File Descriptions - Insurance Claim Support AI Agent

## Root Level Files

### `app.py`
FastAPI application factory and entry point. Initializes and configures the FastAPI application with all routers (tickets, drafts, knowledge, memory, health). Manages database initialization and directory setup during application startup and shutdown.

### `main.py`
Entry point for running the Insurance Claim Support AI Agent API server. Initializes and starts the FastAPI application with LangMem (long-term memory) and RAG (Retrieval-Augmented Generation) components to process insurance claims with contextual awareness and intelligent recommendations.

### `README.md`
Project overview with installation instructions, features, and usage guide. Provides quick reference for getting started with the Insurance Claim Support AI Agent.

### `pyproject.toml`
Project configuration file defining dependencies, build settings, package metadata, and optional development dependencies (pytest, black, flake8).

### `.gitignore`
Standard Python gitignore file excluding build artifacts, virtual environments, IDE files, OS-specific files, and cache directories.

## Core Package Structure

### `customer_support_agent/`
Main package for the Insurance Claim Support AI Agent. Orchestrates all components needed to process insurance claims intelligently.

#### `customer_support_agent/__init__.py`
Package initialization with comprehensive documentation about the system architecture, workflows, and key components (LangMem, RAG, repositories, services, integrations, API).

#### `customer_support_agent/core/`
Application configuration and settings management.

- **`core/settings.py`**: Configuration class managing environment variables, LLM keys (Groq, OpenAI, Google), storage paths, and database configuration using Pydantic.

- **`core/__init__.py`**: Module documentation covering configuration management, initialization, and environment setup.

#### `customer_support_agent/services/`
Business logic layer implementing core workflows (claim processing, draft generation, memory management, knowledge base operations).

- **`services/__init__.py`**: Comprehensive service layer documentation with responsibilities, patterns, and integration points.

- **`services/draft_service.py`**: Handles creation, serialization, and error handling for AI-generated response drafts. Manages background and manual draft generation, context normalization, and database storage.

- **`services/knowledge_service.py`**: Manages knowledge base ingestion by loading and embedding documents from the knowledge base directory into the RAG system (ChromaDB) for policy retrieval during draft generation.

- **`services/copilot_service.py`**: Generates intelligent AI-powered response drafts for insurance claims by retrieving contextual information from customer history (LangMem) and policy knowledge base (RAG), then querying the LLM for recommendations.

#### `customer_support_agent/repositories/`
Data access layer for SQLite database operations (customers, tickets, drafts).

- **`repositories/__init__.py`**: Repository pattern documentation with CRUD operations and data abstraction.

- **`repositories/sqlite/`**: SQLite-specific repository implementations for database operations.

#### `customer_support_agent/schemas/`
Pydantic models for API request/response contracts and data validation.

- **`schemas/__init__.py`**: Module documentation covering all data models for API contracts across claim registration, agent workflows, and memory management.

- **`schemas/api.py`**: Request/response schemas for insurance claim workbench including TicketCreateRequest, TicketResponse, DraftResponse, and other contract definitions.

#### `customer_support_agent/integrations/`
External system and API connectors (LLMs, RAG, memory systems, tools).

- **`integrations/__init__.py`**: Module documentation covering external integrations: RAG (ChromaDB), LLM services, and memory systems.

- **`integrations/rag/`**: Retrieval-Augmented Generation with ChromaDB for vector search over insurance policy documents.

- **`integrations/memory/`**: Long-term customer context management using LangMem for persistent interaction history storage.

- **`integrations/tools/`**: LLM-callable support utilities (policy lookups, calculations, customer verification).

#### `customer_support_agent/api/`
REST API endpoints and application configuration.

- **`api/app_factory.py`**: FastAPI Application Factory - Creates and configures the FastAPI app with all routers, middleware, and event handlers. Manages database initialization and application lifecycle.

- **`api/dependencies.py`**: FastAPI Dependency Injection Configuration - Provides singleton instances (cached) of services, repositories, and settings using FastAPI's dependency injection system.

- **`api/__init__.py`**: API module documentation covering route structure and endpoint organization.

## Documentation

### `docs/`
Comprehensive project documentation covering architecture, schemas, codebase structure, and quick references.

- **`docs/INDEX.md`**: Navigation guide for all documentation with links to relevant sections for different user types.

- **`docs/DOCUMENTATION_OVERVIEW.md`**: Explains what documentation has been added and how to use it effectively.

- **`docs/CODEBASE_GUIDE.md`**: In-depth guide to project structure, modules, and key components with code examples.

- **`docs/QUICK_REFERENCE.md`**: Module map and quick lookup guide for key classes and functions.

- **`docs/SCHEMA_GUIDE.md`**: Detailed explanation of Pydantic data schemas used throughout the system.

- **`docs/SCHEMA_QUICK_REFERENCE.md`**: Quick reference for all data schemas at a glance.

- **`docs/SCHEMA_ARCHITECTURE_DIAGRAM.md`**: Visual flow diagram showing complete system architecture with all schemas.

- **`docs/TOOLS_DOCUMENTATION.md`**: Documentation for LLM-callable tools that augment AI draft generation.

## Summary

This project provides a complete insurance claim support system with:
- **AI-powered draft generation** using LLMs (Groq, OpenAI, Google Gemini)
- **Long-term memory** (LangMem) for customer interaction history
- **Retrieval-augmented generation** (RAG with ChromaDB) for policy-backed responses
- **REST API** for frontend integration
- **SQLite database** for persistent storage
- **Comprehensive documentation** for developers and users
