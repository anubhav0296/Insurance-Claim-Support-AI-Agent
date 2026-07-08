#!/usr/bin/env python3
"""
Entry point for running the Insurance Claim Support AI Agent API server.

Initializes and starts the FastAPI application with LangMem (long-term memory) and RAG (Retrieval-Augmented Generation)
components to process insurance claims with contextual awareness and intelligent recommendations.
"""

import uvicorn
from uvicorn.config import LOGGING_CONFIG
import copy
from customer_support_agent.api.app_factory import create_app
from customer_support_agent.core.settings import get_settings

app = create_app()

def _build_log_config() -> dict:
    log_config = copy.deepcopy(LOGGING_CONFIG)
    log_config["root"] = {"handlers": ["default"], "level": "INFO"}
    loggers = log_config.setdefault("loggers", {})
    loggers["customer_support_agent"] = {
        "handlers": ["default"],
        "level": "INFO",
        "propagate": False
    }
    return log_config


def main():
    """
    Initialize and start the AI-powered insurance claim support server.
    
    Configures and runs the FastAPI application on the specified host and port.
    The server provides REST endpoints for claim registration, draft generation, memory management, and knowledge queries.
    """
    settings = get_settings()
    # app = create_app(settings)
    
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=False,
        log_config=_build_log_config(),
        log_level="info"
    )


if __name__ == "__main__":
    main()