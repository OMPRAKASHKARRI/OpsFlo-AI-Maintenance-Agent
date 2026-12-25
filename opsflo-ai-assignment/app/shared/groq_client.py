"""The only module that talks to the Groq SDK."""
import logging
from typing import Any

import groq

from app.core.config import Settings
from app.core.exceptions import (
    LLMInvalidResponseError,
    LLMRateLimitError,
    LLMTimeoutError,
    LLMUnavailableError,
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
            logger.warning("Groq rejected the request or the model output (400).")
            raise LLMInvalidResponseError() from exc
        except groq.APIError as exc:
            logger.error("Groq API error: %s", type(exc).__name__)
            raise LLMUnavailableError() from exc
        if not response.choices:
            raise LLMInvalidResponseError()
        return response.choices[0].message
