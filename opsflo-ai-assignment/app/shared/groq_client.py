"""The only module that talks to the Groq SDK."""
import logging
import re
from typing import Any

import groq

from app.core.config import Settings
from app.core.exceptions import (
    LLMInvalidResponseError,
    LLMRateLimitError,
    LLMTimeoutError,
    LLMUnavailableError,
    ToolSelectionRejected,
)

logger = logging.getLogger(__name__)


class GroqClient:
    def __init__(self, settings: Settings):
        self.model = settings.groq_model
        self._client = None
        if settings.groq_api_key:
            # The SDK retries connection errors, timeouts, 429 and 5xx with backoff.
            self._client = groq.Groq(
                api_key=settings.groq_api_key,
                timeout=settings.groq_timeout,
                max_retries=settings.groq_max_retries,
            )

    def complete(self, messages: list[dict], **options: Any):
        """Return the first choice's message, or raise an application error."""
        if self._client is None:
            raise LLMUnavailableError("GROQ_API_KEY is not configured.")
        if self.model.startswith("openai/gpt-oss"):
            options.setdefault("reasoning_effort", "low")
        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0,
                max_completion_tokens=2048,
                **options,
            )
        except groq.APITimeoutError as exc:  # subclass of APIConnectionError: keep first
            raise LLMTimeoutError() from exc
        except groq.RateLimitError as exc:
            raise LLMRateLimitError() from exc
        except groq.BadRequestError as exc:
            # Never log raw provider bodies, prompts or failed generations.
            body = exc.body if isinstance(exc.body, dict) else {}
            error = body["error"] if isinstance(body.get("error"), dict) else body
            code = str(error.get("code") or "unspecified")
            if not re.fullmatch(r"[a-z_]{1,64}", code) or code.startswith("gsk_"):
                code = "unspecified"
            logger.warning("Groq HTTP 400 model=%s code=%s", self.model, code)
            if options.get("tool_choice") == "auto" and code in {
                "tool_use_failed", "invalid_tool_call", "tool_call_validation_failed",
                "json_validate_failed", "invalid_request_error", "unspecified",
            }:
                raise ToolSelectionRejected(code) from exc
            raise LLMInvalidResponseError() from exc
        except groq.APIError as exc:
            logger.error("Groq API error: %s", type(exc).__name__)
            raise LLMUnavailableError() from exc
        if not response.choices:
            raise LLMInvalidResponseError()
        return response.choices[0].message
