"""
AI client abstraction layer.

Supports Anthropic (primary) and a keyword-based fallback when no provider is
configured.  Only one LLM call is made per user message (intent extraction +
natural reply in a single request).  The LLM is never used for DB writes.
"""

from __future__ import annotations

import json
import logging
import os
import re
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

_INTENT_SYSTEM_PROMPT = """\
You are a logistics ERP assistant for LOGIMATE. Extract the user's intent from their
message and return ONLY a valid JSON object — no prose, no markdown fences.

Available actions:
{action_list}

JSON format:
{{
    "is_action": true or false,
    "action_type": "<action_name>" or null,
    "extracted_fields": {{"field": "value", ...}},
    "natural_reply": "<helpful, professional reply to the user>"
}}

Rules:
- Set is_action=true only if the user wants to perform one of the listed operations.
- action_type must exactly match one of the available action names, or be null.
- extracted_fields contains values the user explicitly stated (dates, numbers, names, codes).
- Never invent values; only extract what the user wrote.
- natural_reply must be a clear, friendly response (not the raw JSON).
- For conversational/general messages set is_action=false.
"""


def _parse_json_response(text: str) -> dict:
    """Extract and parse the first JSON object from the LLM response."""
    text = text.strip()
    # Strip markdown code fences if present
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        text = match.group(0)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        logger.warning("Failed to parse LLM JSON response: %s", text[:200])
        return {
            "is_action": False,
            "action_type": None,
            "extracted_fields": {},
            "natural_reply": (
                "I understood your message but couldn't determine the exact action. "
                "Could you rephrase or be more specific?"
            ),
        }


class BaseAIClient(ABC):
    @abstractmethod
    def extract_intent(
        self, message: str, history: list[dict], action_list: str
    ) -> dict:
        """Return parsed intent dict from the user message."""

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if the underlying provider is reachable."""


class AnthropicClient(BaseAIClient):
    def __init__(self) -> None:
        try:
            import anthropic  # noqa: PLC0415

            self._client = anthropic.Anthropic(
                api_key=os.getenv("AI_API_KEY", ""),
                timeout=float(os.getenv("AI_TIMEOUT_SECONDS", "30")),
            )
            self._model = os.getenv("AI_MODEL", "claude-haiku-4-5-20251001")
            self._max_tokens = int(os.getenv("AI_MAX_TOKENS", "512"))
            self._anthropic = anthropic
        except ImportError as exc:
            raise RuntimeError(
                "anthropic package not installed. Run: pip install anthropic"
            ) from exc

    def is_available(self) -> bool:
        return bool(os.getenv("AI_API_KEY", ""))

    def extract_intent(
        self, message: str, history: list[dict], action_list: str
    ) -> dict:
        system = _INTENT_SYSTEM_PROMPT.format(action_list=action_list)
        # Keep last 8 turns for context; LLM context window is limited
        messages = history[-8:] + [{"role": "user", "content": message}]
        try:
            response = self._client.messages.create(
                model=self._model,
                max_tokens=self._max_tokens,
                system=system,
                messages=messages,
            )
            raw = response.content[0].text
            return _parse_json_response(raw)
        except Exception as exc:
            logger.error("Anthropic API error: %s", exc)
            return {
                "is_action": False,
                "action_type": None,
                "extracted_fields": {},
                "natural_reply": (
                    "I'm having trouble connecting to the AI service right now. "
                    "Please try again in a moment."
                ),
            }


class FallbackClient(BaseAIClient):
    """Keyword-based fallback when no AI provider is configured."""

    _KEYWORDS: dict[str, list[str]] = {
        "create_air_import_hawb": ["create hawb", "new hawb", "add hawb", "register hawb"],
        "update_hawb_status": [
            "update status",
            "change status",
            "mark delivered",
            "mark arrived",
            "status update",
        ],
        "get_job_profitability": [
            "profitability",
            "profit",
            "job profit",
            "p&l",
            "revenue",
        ],
        "get_job_details": ["job detail", "show job", "get job", "job info"],
        "list_air_import_hawbs": ["list hawb", "show hawb", "hawb list"],
        "list_jobs": ["list jobs", "show jobs", "all jobs", "jobs list"],
        "get_outstanding_statement": [
            "outstanding",
            "statement",
            "balance",
            "unpaid",
            "receivable",
        ],
    }

    def is_available(self) -> bool:
        return True

    def extract_intent(
        self, message: str, history: list[dict], action_list: str
    ) -> dict:
        msg_lower = message.lower()
        for action_type, keywords in self._KEYWORDS.items():
            if any(kw in msg_lower for kw in keywords):
                return {
                    "is_action": True,
                    "action_type": action_type,
                    "extracted_fields": {},
                    "natural_reply": (
                        f"I can help with that. Let me check what information is required."
                    ),
                }
        return {
            "is_action": False,
            "action_type": None,
            "extracted_fields": {},
            "natural_reply": (
                "Hi! I'm your LOGIMATE assistant. I can help you:\n"
                "- Create or update air import HAWBs\n"
                "- Check job profitability\n"
                "- List jobs and shipments\n"
                "- Get outstanding customer statements\n\n"
                "What would you like to do?"
            ),
        }


def get_ai_client() -> BaseAIClient:
    """Return the configured AI client, falling back gracefully."""
    provider = os.getenv("AI_PROVIDER", "anthropic").lower()
    api_key = os.getenv("AI_API_KEY", "")

    if not api_key:
        logger.info("AI_API_KEY not set — using keyword fallback client")
        return FallbackClient()

    if provider == "anthropic":
        try:
            client = AnthropicClient()
            return client
        except RuntimeError as exc:
            logger.warning("%s — falling back to keyword client", exc)
            return FallbackClient()

    logger.warning("Unknown AI_PROVIDER=%r — using keyword fallback", provider)
    return FallbackClient()
