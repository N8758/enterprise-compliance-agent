import time
from typing import Any

from groq import Groq

from app.config import settings


class GroqClient:
    """
    Client wrapper for the Groq API.

    Responsibilities:
    - Connect to Groq
    - Send chat completion requests
    - Return generated text
    - Track latency
    - Track token usage
    - Estimate cost
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
    ) -> None:
        self.api_key = (
            api_key
            or settings.GROQ_API_KEY
        )

        self.model = (
            model
            or settings.GROQ_MODEL
        )

        if not self.api_key:
            raise ValueError(
                "GROQ_API_KEY is not configured."
            )

        self.client = Groq(
            api_key=self.api_key
        )

    # ============================================================
    # CHAT COMPLETION
    # ============================================================

    def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> dict[str, Any]:
        """
        Generate a response using Groq.

        Returns:

        {
            "content": "...",
            "model": "...",
            "tokens_used": 123,
            "prompt_tokens": 50,
            "completion_tokens": 73,
            "latency_ms": 500,
            "estimated_cost": 0.0001
        }
        """

        if not prompt or not prompt.strip():
            raise ValueError(
                "Prompt cannot be empty."
            )

        messages: list[dict[str, str]] = []

        if system_prompt:
            messages.append(
                {
                    "role": "system",
                    "content": system_prompt,
                }
            )

        messages.append(
            {
                "role": "user",
                "content": prompt,
            }
        )

        return self.chat(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    # ============================================================
    # CHAT
    # ============================================================

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> dict[str, Any]:
        """
        Send a list of messages to Groq.
        """

        if not messages:
            raise ValueError(
                "Messages cannot be empty."
            )

        start_time = time.perf_counter()

        try:
            response = (
                self.client
                .chat
                .completions
                .create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=False,
                )
            )

        except Exception as exc:
            latency_ms = self._calculate_latency(
                start_time
            )

            raise RuntimeError(
                f"Groq API request failed "
                f"after {latency_ms} ms: {exc}"
            ) from exc

        latency_ms = self._calculate_latency(
            start_time
        )

        content = ""

        if response.choices:
            content = (
                response
                .choices[0]
                .message
                .content
                or ""
            )

        usage = getattr(
            response,
            "usage",
            None,
        )

        prompt_tokens = int(
            getattr(
                usage,
                "prompt_tokens",
                0,
            )
            or 0
        )

        completion_tokens = int(
            getattr(
                usage,
                "completion_tokens",
                0,
            )
            or 0
        )

        total_tokens = int(
            getattr(
                usage,
                "total_tokens",
                prompt_tokens + completion_tokens,
            )
            or 0
        )

        estimated_cost = (
            self.estimate_cost(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
            )
        )

        return {
            "content": content,
            "model": self.model,
            "tokens_used": total_tokens,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "latency_ms": latency_ms,
            "estimated_cost": estimated_cost,
            "provider": "groq",
            "raw_response": response,
        }

    # ============================================================
    # SIMPLE TEXT METHOD
    # ============================================================

    def generate_text(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> str:
        """
        Generate text and return only the response content.
        """

        result = self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return result["content"]

    # ============================================================
    # COST
    # ============================================================

    def estimate_cost(
        self,
        prompt_tokens: int,
        completion_tokens: int,
    ) -> float:
        """
        Estimate Groq API cost.

        IMPORTANT:
        Pricing changes over time, so this is deliberately
        configurable rather than treated as an authoritative
        billing calculation.

        Set the values here according to the model/pricing
        you actually use.
        """

        # Approximate placeholders for project-level tracking.
        # Update these values if you want exact current pricing.
        input_price_per_million = 0.59
        output_price_per_million = 0.79

        input_cost = (
            prompt_tokens
            / 1_000_000
        ) * input_price_per_million

        output_cost = (
            completion_tokens
            / 1_000_000
        ) * output_price_per_million

        return round(
            input_cost + output_cost,
            8,
        )

    # ============================================================
    # HEALTH CHECK
    # ============================================================

    def health_check(self) -> bool:
        """
        Verify that Groq is reachable.

        Returns True if a simple completion succeeds.
        """

        try:
            result = self.generate(
                prompt="Reply with exactly: OK",
                temperature=0,
                max_tokens=10,
            )

            return bool(
                result["content"]
            )

        except Exception:
            return False

    # ============================================================
    # HELPERS
    # ============================================================

    @staticmethod
    def _calculate_latency(
        start_time: float,
    ) -> int:
        """
        Calculate elapsed time in milliseconds.
        """

        elapsed = (
            time.perf_counter()
            - start_time
        )

        return int(
            elapsed * 1000
        )


# ================================================================
# SHARED CLIENT
# ================================================================

_groq_client: GroqClient | None = None


def get_groq_client() -> GroqClient:
    """
    Return a shared Groq client.
    """

    global _groq_client

    if _groq_client is None:
        _groq_client = GroqClient()

    return _groq_client