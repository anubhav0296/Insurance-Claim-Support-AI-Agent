"""
SupportCopilot Service - LLM-powered Draft Generation.

Generates intelligent AI-powered response drafts for insurance claims by retrieving contextual information
from customer history (LangMem) and policy knowledge base (RAG), then querying the LLM for recommendations.
"""

from __future__ import annotations

import json
import re
from typing import Any

from langchain.agents import create_agent
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import InMemorySaver

from customer_support_agent.core.settings import Settings
from customer_support_agent.integrations.memory import (
    CustomerMemoryStore,
)
from customer_support_agent.integrations.rag.chroma_kb import KnowledgeBaseService
from customer_support_agent.integrations.tools.support_tools import get_support_tools


class SupportCopilot:
    """Main service for generating AI-powered insurance claim support responses using LLM, memory, and knowledge base."""
    
    def __init__(self, settings: Settings):
        """Initialize the SupportCopilot with LLM, agent, memory store, and knowledge base."""
        if not settings.groq_api_key:
            raise RuntimeError(
                "GROQ_API_KEY is missing. Add it in .env before generating drafts."
            )
        self._settings = settings
        self._llm = ChatGroq(
            model=settings.groq_model,
            groq_api_key=settings.groq_api_key,
            temperature=settings.llm_temperature,
        )
        self._tools = get_support_tools()
        self._agent = create_agent(
            model=self._llm,
            tools=self._tools,
            checkpointer=InMemorySaver(),
            name="support_copilot_agent",
        )

        self._memory_error: str | None = None
        self.memory: CustomerMemoryStore | None = None

        try:
            self.memory = CustomerMemoryStore(settings=settings, llm=self._llm)
        except Exception as exc:
            self._memory_error = str(exc)
        self.rag = KnowledgeBaseService(settings=settings)

    
    def generate_draft(self, ticket: dict[str, Any], customer: dict[str, Any]) -> dict[str, Any]:
        """Generate an AI-powered draft response for a ticket by combining memory, knowledge base, and agent reasoning."""
        # Combine ticket subject and description into a single search query
        query = f"{ticket['subject']}\n{ticket['description']}"
        customer_email = customer["email"]

        # Retrieve relevant customer memories and knowledge base entries
        memory_hits = self._search_memory_scopes(
            query=query,
            customer_email=customer_email,
            customer_company=customer.get("company"),
            limit=self._settings.mem0_top_k,
        )
        kb_hits = self.rag.search(query=query, top_k=self._settings.rag_top_k)

        # Build system and user prompts with context from memory and knowledge base
        system_prompt = self._build_system_prompt(memory_hits=memory_hits, kb_hits=kb_hits)
        user_prompt = self._build_user_prompt(ticket=ticket, customer=customer)

        # Invoke the agent with context to generate draft and tool calls
        agent_result = self._agent.invoke(
            {
                "messages": [
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=user_prompt),
                ]
            },
            config={
                "configurable": {
                    "thread_id": self._thread_id_for_ticket(ticket=ticket, customer=customer),
                },
                "recursion_limit": 40,
            },
        )
        # Extract the final draft and any tool calls made by the agent
        draft_text, tool_calls = self._extract_agent_draft_and_tool_calls(agent_result)
        used_fallback = False
        # If agent didn't produce a draft, use fallback LLM generation with context summaries
        if not draft_text:
            draft_text = self._fallback_generate_text(
                ticket=ticket,
                customer=customer,
                memory_hits=memory_hits,
                kb_hits=kb_hits,
                tool_calls=tool_calls,
            )
            used_fallback = True
        # As final fallback, use deterministic template-based response
        if not draft_text:
            draft_text = self._deterministic_fallback(ticket=ticket, customer=customer, tool_calls=tool_calls)
            used_fallback = True

        # Build context object containing all signals and details used in generation
        context_used = self._build_context(
            ticket=ticket,
            customer=customer,
            memory_hits=memory_hits,
            kb_hits=kb_hits,
            tool_calls=tool_calls,
        )
        if self._memory_error:
            context_used.setdefault("errors", []).append(f"Memory disabled: {self._memory_error}")
        if used_fallback:
            context_used.setdefault("errors", []).append(
                "Primary tool-call response had empty content; fallback synthesis was used."
            )
        context_used["agent_runtime"] = "langchain_create_agent"

        return {
            "draft": draft_text,
            "context_used": context_used,
        }

    def save_accepted_resolution(
        self,
        customer_email: str,
        customer_company: str | None,
        ticket_subject: str,
        ticket_description: str,
        draft_content: str,
        context_used: dict[str, Any] | None = None,
    ) -> None:
        """Save an accepted draft to customer memory for future reference and learning."""
        # Extract entities (regions, integrations, plans) from ticket and draft for memory linking
        entity_links = self._extract_entity_links(
            ticket_subject=ticket_subject,
            ticket_description=ticket_description,
            draft_content=draft_content,
            context_used=context_used or {},
        )
        # Save resolution to memory for both customer and company scopes
        for scope_user_id in self._memory_scope_ids(
            customer_email=customer_email,
            customer_company=customer_company,
        ):
            self.memory.add_resolution(
                user_id=scope_user_id,
                ticket_subject=ticket_subject,
                ticket_description=ticket_description,
                accepted_draft=draft_content,
                entity_links=entity_links,
            )

    def list_customer_memories(
        self,
        customer_email: str,
        customer_company: str | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """List all stored memories for a customer and their company (deduplicated)."""
        scope_user_ids = self._memory_scope_ids(
            customer_email=customer_email,
            customer_company=customer_company,
        )
        raw_hits: list[dict[str, Any]] = []
        for scope_user_id in scope_user_ids:
            hits = self.memory.list_memories(user_id=scope_user_id, limit=max(1, limit))
            raw_hits.extend(self._annotate_memory_scope(hits=hits, scope_user_id=scope_user_id))
        return self._dedupe_memory_hits(raw_hits, limit=max(1, limit))

    def search_customer_memories(
        self,
        customer_email: str,
        query: str,
        customer_company: str | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """Search memories for a customer and company across both scopes."""
        return self._search_memory_scopes(
            query=query,
            customer_email=customer_email,
            customer_company=customer_company,
            limit=limit,
        )


    def _search_memory_scopes(
        self,
        query: str,
        customer_email: str,
        customer_company: str | None,
        limit: int,
    ) -> list[dict[str, Any]]:
        """Search memories across customer and company scopes, returning deduplicated results."""
        # Search each scope independently, annotate with scope info, then deduplicate
        per_scope_limit = max(1, limit)
        scope_user_ids = self._memory_scope_ids(
            customer_email=customer_email,
            customer_company=customer_company,
        )
        raw_hits: list[dict[str, Any]] = []
        for scope_user_id in scope_user_ids:
            hits = self.memory.search(query=query, user_id=scope_user_id, limit=per_scope_limit)
            raw_hits.extend(self._annotate_memory_scope(hits=hits, scope_user_id=scope_user_id))
        return self._dedupe_memory_hits(raw_hits, limit=per_scope_limit * len(scope_user_ids))
    
    def _memory_scope_ids(self, customer_email: str, customer_company: str | None) -> list[str]:
        """Generate memory scope IDs for both customer and company levels."""
        # Customer scope is always their email (normalized to lowercase)
        scope_user_ids = [customer_email.strip().lower()]
        # Company scope is optional, formatted as 'company::normalized_name'
        company_scope = self._company_scope_user_id(customer_company)
        if company_scope:
            scope_user_ids.append(company_scope)
        return self._unique_ordered(scope_user_ids)

    @staticmethod
    def _company_scope_user_id(customer_company: str | None) -> str | None:
        """Generate a normalized company scope ID; returns None if company name is empty."""
        if not customer_company:
            return None
        lowered = customer_company.strip().lower()
        if not lowered:
            return None
        # Replace non-alphanumeric characters with hyphens for safe ID generation
        normalized = re.sub(r"[^a-z0-9]+", "-", lowered).strip("-")
        if not normalized:
            return None
        return f"company::{normalized}"
    
    @staticmethod
    def _annotate_memory_scope(
        hits: list[dict[str, Any]],
        scope_user_id: str,
    ) -> list[dict[str, Any]]:
        """Add scope metadata to memory hits to indicate whether they're from customer or company level."""
        annotated: list[dict[str, Any]] = []
        # Determine if scope is company-level or customer-level based on ID format
        scope = "company" if scope_user_id.startswith("company::") else "customer"
        for hit in hits:
            item = dict(hit)
            metadata = dict(item.get("metadata") or {})
            metadata.setdefault("scope", scope)
            metadata.setdefault("scope_user_id", scope_user_id)
            item["metadata"] = metadata
            annotated.append(item)
        return annotated


    @staticmethod
    def _dedupe_memory_hits(hits: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
        """Remove duplicate memory entries based on normalized text content, respecting limit."""
        deduped: list[dict[str, Any]] = []
        seen: set[str] = set()
        for hit in hits:
            memory_text = str(hit.get("memory", "")).strip()
            if not memory_text:
                continue
            # Use lowercase text as deduplication key to catch case variations
            key = memory_text.lower()
            if key in seen:
                continue
            seen.add(key)
            deduped.append(hit)
            # Stop after reaching limit
            if len(deduped) >= max(1, limit):
                break
        return deduped

    @staticmethod
    def _extract_content(response: Any) -> str:
        """Extract text content from LLM response object, handling both list and string formats."""
        content = getattr(response, "content", response)
        # If content is a list (common in LLM responses), join items with newlines
        if isinstance(content, list):
            return "\n".join(str(item) for item in content)
        return str(content)

    @staticmethod
    def _format_memory(memory_hits: list[dict[str, Any]]) -> str:
        """Format customer memories as a bulleted list for inclusion in prompts."""
        if not memory_hits:
            return "- No prior customer memories found."

        lines = []
        for item in memory_hits:
            lines.append(f"- {item.get('memory', '').strip()}")
        return "\n".join(lines)

    @staticmethod
    def _format_kb(kb_hits: list[dict[str, Any]]) -> str:
        """Format knowledge base entries as a bulleted list with sources for inclusion in prompts."""
        if not kb_hits:
            return "- No relevant knowledge-base chunks found."

        lines = []
        for item in kb_hits:
            source = item.get("source", "unknown")
            snippet = item.get("content", "").strip()
            lines.append(f"- [{source}] {snippet}")
        return "\n".join(lines)

    def _build_system_prompt(self, memory_hits: list[dict[str, Any]], kb_hits: list[dict[str, Any]]) -> str:
        """Construct system prompt with role, context, and output constraints for the LLM agent."""
        return (
            "You are an AI copilot for insurance claims adjusters handling auto claims. "
            "Write concise, factual, and actionable coverage recommendations. "
            "If needed, call tools to verify policy/plan details or claimant workload before finalizing.\n\n"
            "Customer Memory Context:\n"
            f"{self._format_memory(memory_hits)}\n\n"
            "Knowledge Base Context:\n"
            f"{self._format_kb(kb_hits)}\n\n"
            "Output rules:\n"
            "1) Provide a recommended coverage decision with reasoning and confidence.\n"
            "2) Include clear next steps and required documents if information is incomplete.\n"
            "3) Reference KB/tool facts when relevant, without exposing internal chain-of-thought.\n"
            "4) Never present a denial as an autonomous final decision; a licensed adjuster must approve.\n"
            "5) Keep response under 220 words unless additional detail is necessary."
        )

    @staticmethod
    def _build_user_prompt(ticket: dict[str, Any], customer: dict[str, Any]) -> str:
        """Construct user prompt with ticket and customer details."""
        return (
            f"Customer: {customer.get('name') or 'Unknown'} ({customer['email']})\n"
            f"Company: {customer.get('company') or 'Unknown'}\n"
            f"Ticket Subject: {ticket['subject']}\n"
            f"Ticket Priority: {ticket.get('priority', 'medium')}\n"
            f"Ticket Description:\n{ticket['description']}\n\n"
            "Create a draft response for the support agent. "
            "Use tools when the ticket likely needs billing, plan, or account-level checks."
        )

    @staticmethod
    def _thread_id_for_ticket(ticket: dict[str, Any], customer: dict[str, Any]) -> str:
        """Generate a unique thread ID for agent state persistence; uses ticket ID or fallback to customer email."""
        ticket_id = ticket.get("id")
        if ticket_id is not None:
            return f"ticket::{ticket_id}"

        # Fallback to customer email if ticket ID is missing
        customer_email = str(customer.get("email") or "").strip().lower()
        if customer_email:
            return f"ticket::{customer_email}"
        return "ticket::unknown"

    def _extract_agent_draft_and_tool_calls(
        self, agent_result: Any
    ) -> tuple[str, list[dict[str, Any]]]:
        """Extract final draft text and tool call details from agent execution result."""
        # Handle both dict and object response formats
        raw_messages: Any
        if isinstance(agent_result, dict):
            raw_messages = agent_result.get("messages") or []
        else:
            raw_messages = getattr(agent_result, "messages", []) or []

        # Filter to only BaseMessage instances
        messages = [item for item in raw_messages if isinstance(item, BaseMessage)]

        # Find the last AIMessage with content to get the final draft
        draft_text = ""
        for message in reversed(messages):
            if not isinstance(message, AIMessage):
                continue
            candidate = self._extract_content(message).strip()
            if candidate:
                draft_text = candidate
                break

        # Build a map of tool call results indexed by tool_call_id
        tool_messages_by_id: dict[str, ToolMessage] = {}
        for message in messages:
            if isinstance(message, ToolMessage) and message.tool_call_id:
                tool_messages_by_id[message.tool_call_id] = message

        # Extract all tool calls and their results from AI messages
        tool_calls: list[dict[str, Any]] = []
        for message in messages:
            if not isinstance(message, AIMessage):
                continue

            # Each AIMessage can have multiple tool_calls
            pending_calls = getattr(message, "tool_calls", None) or []
            for call in pending_calls:
                tool_name = call.get("name")
                tool_id = call.get("id")
                args = call.get("args")
                safe_tool_name = tool_name or "unknown_tool"

                # Initialize trace with tool metadata
                trace: dict[str, Any] = {
                    "tool_name": safe_tool_name,
                    "tool_call_id": tool_id,
                    "arguments": args if isinstance(args, dict) else {},
                }

                # Look up the result for this tool call
                tool_message = tool_messages_by_id.get(str(tool_id)) if tool_id is not None else None
                # If no result found, mark as skipped
                if not tool_message:
                    trace.update(
                        {
                            "status": "skipped",
                            "summary": f"Tool '{safe_tool_name}' was requested but no result was returned.",
                            "output": None,
                            "output_text": f"Tool '{safe_tool_name}' produced no output.",
                        }
                    )
                    tool_calls.append(trace)
                    continue

                # Extract and parse tool output
                output_text = self._extract_content(tool_message)
                parsed_output, output_text = self._parse_tool_output(output_text)
                summary = self._tool_summary(parsed_output=parsed_output, output_text=output_text)
                # Check tool message status to determine if execution had errors
                status = "error" if getattr(tool_message, "status", None) == "error" else "ok"
                trace.update(
                    {
                        "status": status,
                        "summary": summary,
                        "output": parsed_output,
                        "output_text": output_text,
                    }
                )
                tool_calls.append(trace)

        return draft_text, tool_calls

    @staticmethod
    def _parse_tool_output(raw_output: Any) -> tuple[dict[str, Any] | None, str]:
        """Attempt to parse tool output as JSON; return parsed dict and original text."""
        # If output is already a dict, return it directly
        if isinstance(raw_output, dict):
            return raw_output, json.dumps(raw_output)

        output_text = str(raw_output)
        try:
            # Try to parse as JSON
            parsed = json.loads(output_text)
            if isinstance(parsed, dict):
                return parsed, output_text
        except json.JSONDecodeError:
            # If JSON parsing fails, return None for parsed output
            pass
        return None, output_text

    
    @staticmethod
    def _tool_summary(parsed_output: dict[str, Any] | None, output_text: str) -> str:
        """Extract summary from parsed tool output; fallback to raw output text."""
        if parsed_output:
            # Try to get 'summary' key from parsed JSON output
            summary = parsed_output.get("summary")
            if summary:
                return str(summary)
        return output_text

    def _build_context(
        self,
        ticket: dict[str, Any],
        customer: dict[str, Any],
        memory_hits: list[dict[str, Any]],
        kb_hits: list[dict[str, Any]],
        tool_calls: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Build comprehensive context object with metadata, signals, and details used in draft generation."""
        # Extract unique knowledge sources from hits
        knowledge_sources = self._unique_ordered(
            [str(item.get("source")) for item in kb_hits if item.get("source")]
        )
        # Count tool calls that had errors
        tool_errors = [item for item in tool_calls if item.get("status") != "ok"]

        return {
            "version": 2,
            # Core metadata
            "ticket": {
                "id": ticket.get("id"),
                "subject": ticket.get("subject"),
                "priority": ticket.get("priority"),
                "status": ticket.get("status"),
            },
            "customer": {
                "id": customer.get("id"),
                "email": customer.get("email"),
                "name": customer.get("name"),
                "company": customer.get("company"),
            },
            # Signal counts and sources
            "signals": {
                "memory_hit_count": len(memory_hits),
                "knowledge_hit_count": len(kb_hits),
                "tool_call_count": len(tool_calls),
                "tool_error_count": len(tool_errors),
                "knowledge_sources": knowledge_sources,
            },
            # Top 3 highlights from each source for quick review
            "highlights": {
                "memory": [self._trim_text(item.get("memory", "")) for item in memory_hits[:3]],
                "knowledge": [
                    self._trim_text(
                        f"[{item.get('source', 'unknown')}] {item.get('content', '')}"
                    )
                    for item in kb_hits[:3]
                ],
                "tools": [self._trim_text(item.get("summary", "")) for item in tool_calls[:3]],
            },
            "memory_hits": memory_hits,
            "knowledge_hits": kb_hits,
            "tool_calls": tool_calls,
        }

    
    @staticmethod
    def _unique_ordered(values: list[str]) -> list[str]:
        """Remove duplicates from list while preserving order."""
        seen: set[str] = set()
        ordered: list[str] = []
        for value in values:
            # Skip if already seen
            if value in seen:
                continue
            seen.add(value)
            ordered.append(value)
        return ordered

    @staticmethod
    def _trim_text(text: Any, limit: int = 180) -> str:
        """Truncate text to limit with ellipsis if longer."""
        clean = str(text or "").strip()
        if len(clean) <= limit:
            return clean
        return f"{clean[: limit - 3]}..."

    def _extract_entity_links(
        self,
        ticket_subject: str,
        ticket_description: str,
        draft_content: str,
        context_used: dict[str, Any],
    ) -> list[str]:
        """Extract entities (endpoints, HTTP codes, regions, integrations, plans) from ticket and draft for memory linking."""
        # Merge all relevant text for entity extraction
        merged_text = f"{ticket_subject}\n{ticket_description}\n{draft_content}"
        merged_lower = merged_text.lower()
        links: list[str] = []

        # Extract API endpoints (patterns like /api/users, /v2/endpoint)
        endpoints = re.findall(r"/[a-zA-Z0-9][a-zA-Z0-9/_-]{2,}", merged_text)
        for endpoint in self._unique_ordered(endpoints)[:3]:
            links.append(f"endpoint:{endpoint}")

        # Extract HTTP status codes (4xx, 5xx)
        status_codes = re.findall(r"\b([45]\d\d)\b", merged_text)
        for code in self._unique_ordered(status_codes)[:4]:
            links.append(f"http_status:{code}")

        # Extract geographic regions based on keywords
        regions = [
            ("EU", [" eu ", "europe", "emea"]),
            ("US", [" us ", "united states", "na "]),
            ("APAC", [" apac ", "asia pacific"]),
            ("India", [" india ", " in "]),
        ]
        padded = f" {merged_lower} "
        for region, markers in regions:
            if any(marker in padded for marker in markers):
                links.append(f"region:{region}")

        # Extract known integrations mentioned in text
        integrations = ["shopify", "stripe", "salesforce", "slack", "quickbooks", "hubspot", "zendesk"]
        for integration in integrations:
            if integration in merged_lower:
                links.append(f"integration:{integration}")

        # Extract plan tier and risk level from tool outputs
        for tool_call in context_used.get("tool_calls", []):
            output = tool_call.get("output") or {}
            details = output.get("details") if isinstance(output, dict) else None
            if not isinstance(details, dict):
                continue
            plan = details.get("plan_tier")
            if plan:
                links.append(f"plan:{plan}")
            risk = details.get("risk_level")
            if risk:
                links.append(f"billing_risk:{risk}")

        # Return unique ordered links, capped at 12
        return self._unique_ordered([item for item in links if item])[:12]



    def _fallback_generate_text(
        self,
        ticket: dict[str, Any],
        customer: dict[str, Any],
        memory_hits: list[dict[str, Any]],
        kb_hits: list[dict[str, Any]],
        tool_calls: list[dict[str, Any]],
    ) -> str:
        """Generate draft text via LLM when agent doesn't return a valid response (first fallback)."""
        # Summarize tool results
        tool_summaries = [
            self._trim_text(item.get("summary") or item.get("output_text", ""))
            for item in tool_calls
            if item.get("summary") or item.get("output_text")
        ]
        # Summarize memories and knowledge for fallback context
        memory_summaries = [self._trim_text(item.get("memory", "")) for item in memory_hits[:3]]
        kb_summaries = [
            self._trim_text(f"[{item.get('source', 'unknown')}] {item.get('content', '')}")
            for item in kb_hits[:3]
        ]

        fallback_system = (
            "You are an AI support copilot. Produce only the final customer-facing draft reply. "
            "No tool calls."
        )
        fallback_user = (
            f"Customer: {customer.get('name') or 'Unknown'} ({customer.get('email', 'unknown')})\n"
            f"Company: {customer.get('company') or 'Unknown'}\n"
            f"Ticket subject: {ticket.get('subject', '')}\n"
            f"Ticket description: {ticket.get('description', '')}\n\n"
            "Memory highlights:\n"
            f"{chr(10).join('- ' + item for item in memory_summaries) if memory_summaries else '- none'}\n\n"
            "Knowledge highlights:\n"
            f"{chr(10).join('- ' + item for item in kb_summaries) if kb_summaries else '- none'}\n\n"
            "Tool findings:\n"
            f"{chr(10).join('- ' + item for item in tool_summaries) if tool_summaries else '- none'}\n\n"
            "Write a concise, empathetic draft with clear next steps."
        )

        try:
            response = self._llm.invoke(
                [
                    SystemMessage(content=fallback_system),
                    HumanMessage(content=fallback_user),
                ]
            )
            return self._extract_content(response).strip()
        except Exception:
            # If LLM invocation fails, return empty string to trigger deterministic fallback
            return ""

    def _deterministic_fallback(
        self,
        ticket: dict[str, Any],
        customer: dict[str, Any],
        tool_calls: list[dict[str, Any]],
    ) -> str:
        """Generate draft text deterministically (final fallback) using template with best available tool summary."""
        customer_name = customer.get("name") or customer.get("email") or "there"
        # Find the best tool summary if available
        best_tool_summary = ""
        for item in tool_calls:
            summary = str(item.get("summary") or "").strip()
            if summary:
                best_tool_summary = summary
                break

        # Use best tool summary or generic action line
        action_line = (
            best_tool_summary
            if best_tool_summary
            else "Our support team is reviewing your account and issue details now."
        )

        # Return professional template-based response
        return (
            f"Hi {customer_name},\n\n"
            f"Thanks for reaching out about \"{ticket.get('subject', 'your issue')}\". "
            "I understand how disruptive this can be.\n\n"
            f"{action_line}\n\n"
            "Next, we will continue investigating and share an update with concrete steps shortly.\n\n"
            "Best,\nSupport Team"
        )





