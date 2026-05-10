"""
Phase 16 AI provider abstraction.

Design rules (cost-effective):
  - LLM is called exactly ONCE per user message (intent + field extraction together)
  - LLM receives only compact action summaries — never full code or docs
  - Conversation history is capped at MAX_HISTORY_MESSAGES
  - User input is truncated at MAX_INPUT_CHARS before tokenising
  - LLM never decides permissions, writes to DB, or runs calculations

Provider hierarchy:
  BaseAIProvider   — abstract contract
  AnthropicAIProvider — production (claude-haiku-4-5 by default)
  MockAIProvider   — tests / AI_AGENT_ENABLED=false (fully deterministic)
"""

from __future__ import annotations

import json
import logging
import os
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# Confidence below this threshold triggers a clarification question
CONFIDENCE_THRESHOLD = 0.6

_SYSTEM_PROMPT_TEMPLATE = """\
You are a logistics ERP assistant for LOGIMATE. A user has sent you a message.
Your job is to extract the user's intent and return ONLY a valid JSON object — \
no prose, no markdown, no explanation outside the JSON.

Available actions (send ONLY the action_key field — do not invent new keys):
{action_list}

Required JSON response format (return exactly this schema):
{{
    "action_key": "<one of the action_key values above, or null>",
    "confidence": <float 0.0-1.0>,
    "extracted_payload": {{"field_name": "extracted_value"}},
    "user_friendly_summary": "<brief, professional summary of what you understood>",
    "clarification_question": "<question to ask if unclear, or null>"
}}

Rules:
- action_key MUST exactly match one of the available action_key values above, or null.
- confidence > 0.7 = confident; 0.4-0.7 = uncertain (set clarification_question); < 0.4 = no action
- extracted_payload contains ONLY values the user explicitly stated — never invent data
- For conversational messages or greetings, set action_key=null and confidence=0
- Return null (JSON null) not the string "null" for empty fields
"""


def _parse_intent_json(raw: str) -> dict:
    """Extract and parse the first JSON object from an LLM response."""
    raw = raw.strip()
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if match:
        raw = match.group(0)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        logger.warning("Intent JSON parse failed: %s", raw[:300])
        return {}


# ── IntentResult ──────────────────────────────────────────────────────── #


@dataclass
class IntentResult:
    """Structured output from a single intent-extraction call."""

    action_key: str | None
    confidence: float                        # 0.0 – 1.0
    extracted_payload: dict = field(default_factory=dict)
    user_friendly_summary: str = ""
    clarification_question: str | None = None
    raw_response: str = ""
    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def needs_clarification(self) -> bool:
        return (
            self.action_key is None
            or self.confidence < CONFIDENCE_THRESHOLD
            or bool(self.clarification_question)
        )

    @classmethod
    def from_parsed(cls, data: dict, raw: str = "", **token_kwargs) -> "IntentResult":
        """Build from a parsed JSON dict, with safe field extraction."""
        return cls(
            action_key=data.get("action_key") or None,
            confidence=float(data.get("confidence", 0.0)),
            extracted_payload=data.get("extracted_payload") or {},
            user_friendly_summary=data.get("user_friendly_summary", ""),
            clarification_question=data.get("clarification_question") or None,
            raw_response=raw,
            **token_kwargs,
        )

    @classmethod
    def clarification(cls, question: str) -> "IntentResult":
        """Convenience constructor for a pure clarification response."""
        return cls(
            action_key=None,
            confidence=0.0,
            user_friendly_summary=question,
            clarification_question=question,
        )


# ── Base ──────────────────────────────────────────────────────────────── #


class BaseAIProvider(ABC):
    """Contract every provider must satisfy."""

    @abstractmethod
    def extract_intent(
        self,
        user_message: str,
        available_actions: list[dict],
        conversation_history: list[dict],
    ) -> IntentResult:
        """
        Extract the user's intent from their message.

        Receives:
          user_message        — truncated user text
          available_actions   — compact action summaries (no code/docs)
          conversation_history — recent turns (already capped by caller)

        Must return an IntentResult. Must NOT query the DB or raise.
        """

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if this provider can handle requests."""


# ── MockAIProvider ────────────────────────────────────────────────────── #


class MockAIProvider(BaseAIProvider):
    """
    Fully deterministic provider for tests and offline development.

    Configure it per test by mapping string triggers → IntentResult.
    The first trigger whose text is found (case-insensitive) in the user
    message wins.  If nothing matches, `_default` is returned.
    """

    def __init__(
        self,
        responses: dict[str, IntentResult] | None = None,
        default: IntentResult | None = None,
    ) -> None:
        self._responses: dict[str, IntentResult] = (
            {k.lower(): v for k, v in responses.items()} if responses else {}
        )
        self._default = default or IntentResult.clarification(
            "I'm not sure what you'd like to do. Could you be more specific?"
        )

    def set_response(self, trigger: str, result: IntentResult) -> None:
        self._responses[trigger.lower()] = result

    def extract_intent(
        self,
        user_message: str,
        available_actions: list[dict],
        conversation_history: list[dict],
    ) -> IntentResult:
        msg_lower = user_message.lower()
        for trigger, result in self._responses.items():
            if trigger in msg_lower:
                return result
        return self._default

    def is_available(self) -> bool:
        return True


# ── AnthropicAIProvider ───────────────────────────────────────────────── #


class AnthropicAIProvider(BaseAIProvider):
    """Production provider backed by the Anthropic Claude API."""

    def __init__(self) -> None:
        try:
            import anthropic  # noqa: PLC0415

            self._anthropic = anthropic
            self._client = anthropic.Anthropic(
                api_key=os.getenv("AI_API_KEY", ""),
                timeout=float(os.getenv("AI_TIMEOUT_SECONDS", "30")),
            )
        except ImportError as exc:
            raise RuntimeError(
                "anthropic package not installed. Run: pip install anthropic"
            ) from exc

        self._model = os.getenv("AI_MODEL", "claude-haiku-4-5-20251001")
        self._max_output = int(os.getenv("AI_MAX_OUTPUT_TOKENS", "256"))
        self._temperature = float(os.getenv("AI_TEMPERATURE", "0.1"))

    def is_available(self) -> bool:
        return bool(os.getenv("AI_API_KEY", ""))

    def extract_intent(
        self,
        user_message: str,
        available_actions: list[dict],
        conversation_history: list[dict],
    ) -> IntentResult:
        action_list = json.dumps(available_actions, indent=2)
        system = _SYSTEM_PROMPT_TEMPLATE.format(action_list=action_list)

        messages = conversation_history + [{"role": "user", "content": user_message}]

        try:
            response = self._client.messages.create(
                model=self._model,
                max_tokens=self._max_output,
                system=system,
                messages=messages,
                temperature=self._temperature,
            )
            raw = response.content[0].text
            data = _parse_intent_json(raw)
            if not data:
                return IntentResult.clarification(
                    "I understood your message but couldn't determine an action. "
                    "Could you rephrase?"
                )

            return IntentResult.from_parsed(
                data,
                raw=raw,
                input_tokens=response.usage.input_tokens,
                output_tokens=response.usage.output_tokens,
            )

        except Exception as exc:
            logger.error("AnthropicAIProvider error: %s", exc)
            return IntentResult.clarification(
                "I'm having trouble reaching the AI service right now. "
                "Please try again in a moment."
            )


# ── Factory ───────────────────────────────────────────────────────────── #


def get_ai_provider() -> BaseAIProvider:
    """
    Return the configured AI provider.

    Falls back to MockAIProvider (offline mode) when:
      - AI_AGENT_ENABLED=false
      - AI_API_KEY is not set
      - The anthropic package is not installed
    """
    enabled = os.getenv("AI_AGENT_ENABLED", "true").lower() in ("true", "1", "yes")
    if not enabled:
        logger.info("AI_AGENT_ENABLED=false — using offline MockAIProvider")
        return MockAIProvider()

    api_key = os.getenv("AI_API_KEY", "")
    if not api_key:
        logger.info("AI_API_KEY not set — using offline MockAIProvider")
        return MockAIProvider()

    provider_name = os.getenv("AI_PROVIDER", "anthropic").lower()
    if provider_name == "anthropic":
        try:
            return AnthropicAIProvider()
        except RuntimeError as exc:
            logger.warning("%s — falling back to MockAIProvider", exc)
            return MockAIProvider()

    logger.warning("Unknown AI_PROVIDER=%r — using offline MockAIProvider", provider_name)
    return MockAIProvider()
