from typing import Any

from app.config import settings
from app.llm.groq_client import GroqClient


class LLMProvider:
    """
    Unified LLM provider.

    Supports:

        Gemini
        Groq

    Primary/fallback behavior:

        Gemini
           ↓
        success → return response

        Gemini fails
           ↓
        Groq
           ↓
        return response

    The rest of the application does not need to know
    which provider is currently being used.
    """

    def __init__(self) -> None:
        self.primary_provider = (
            settings.PRIMARY_LLM.lower().strip()
        )

        self.fallback_provider = (
            settings.FALLBACK_LLM.lower().strip()
        )

        self.groq_client: GroqClient | None = None

        self._initialize_clients()

    # ============================================================
    # INITIALIZATION
    # ============================================================

    def _initialize_clients(self) -> None:
        """
        Initialize provider clients.

        Gemini is imported lazily so that the application
        can still start when only Groq is being used.
        """

        if (
            self.primary_provider == "groq"
            or self.fallback_provider == "groq"
        ):
            if settings.GROQ_API_KEY:
                self.groq_client = GroqClient()

    # ============================================================
    # GENERATE
    # ============================================================

    def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> dict[str, Any]:
        """
        Generate an LLM response using the configured
        primary provider.

        If the primary provider fails, the fallback provider
        is attempted automatically.
        """

        if not prompt or not prompt.strip():
            raise ValueError(
                "Prompt cannot be empty."
            )

        errors: list[str] = []

        # --------------------------------------------------------
        # PRIMARY PROVIDER
        # --------------------------------------------------------

        try:
            result = self._generate_with_provider(
                provider=self.primary_provider,
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            result["fallback_used"] = False
            result["primary_provider"] = (
                self.primary_provider
            )

            return result

        except Exception as primary_error:
            errors.append(
                f"{self.primary_provider}: "
                f"{primary_error}"
            )

        # --------------------------------------------------------
        # FALLBACK PROVIDER
        # --------------------------------------------------------

        if (
            self.fallback_provider
            and self.fallback_provider
            != self.primary_provider
        ):
            try:
                result = self._generate_with_provider(
                    provider=self.fallback_provider,
                    prompt=prompt,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )

                result["fallback_used"] = True
                result["primary_provider"] = (
                    self.primary_provider
                )
                result["fallback_reason"] = (
                    errors[-1]
                )

                return result

            except Exception as fallback_error:
                errors.append(
                    f"{self.fallback_provider}: "
                    f"{fallback_error}"
                )

        # --------------------------------------------------------
        # ALL PROVIDERS FAILED
        # --------------------------------------------------------

        raise RuntimeError(
            "All configured LLM providers failed. "
            + " | ".join(errors)
        )

    # ============================================================
    # PROVIDER ROUTING
    # ============================================================

    def _generate_with_provider(
        self,
        provider: str,
        prompt: str,
        system_prompt: str | None,
        temperature: float,
        max_tokens: int,
    ) -> dict[str, Any]:
        """
        Route the request to a specific provider.
        """

        provider = provider.lower().strip()

        if provider == "groq":
            return self._generate_with_groq(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )

        if provider == "gemini":
            return self._generate_with_gemini(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )

        raise ValueError(
            f"Unsupported LLM provider: {provider}"
        )

    # ============================================================
    # GROQ
    # ============================================================

    def _generate_with_groq(
        self,
        prompt: str,
        system_prompt: str | None,
        temperature: float,
        max_tokens: int,
    ) -> dict[str, Any]:
        """
        Generate using Groq.
        """

        if not settings.GROQ_API_KEY:
            raise ValueError(
                "GROQ_API_KEY is not configured."
            )

        if self.groq_client is None:
            self.groq_client = GroqClient()

        return self.groq_client.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    # ============================================================
    # GEMINI
    # ============================================================

    def _generate_with_gemini(
        self,
        prompt: str,
        system_prompt: str | None,
        temperature: float,
        max_tokens: int,
    ) -> dict[str, Any]:
        """
        Generate using Google Gemini.

        Uses Google's current Python GenAI SDK.

        The import is lazy so Groq can still work if Gemini's
        package/key is unavailable.
        """

        if not settings.GEMINI_API_KEY:
            raise ValueError(
                "GEMINI_API_KEY is not configured."
            )

        try:
            from google import genai
            from google.genai import types

        except ImportError as exc:
            raise RuntimeError(
                "Google GenAI SDK is not installed. "
                "Run: pip install google-genai"
            ) from exc

        import time

        start_time = time.perf_counter()

        try:
            client = genai.Client(
                api_key=settings.GEMINI_API_KEY
            )

            contents = prompt

            config_kwargs: dict[str, Any] = {
                "temperature": temperature,
                "max_output_tokens": max_tokens,
            }

            if system_prompt:
                config_kwargs[
                    "system_instruction"
                ] = system_prompt

            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=contents,
                config=types.GenerateContentConfig(
                    **config_kwargs
                ),
            )

        except Exception as exc:
            latency_ms = int(
                (
                    time.perf_counter()
                    - start_time
                )
                * 1000
            )

            raise RuntimeError(
                f"Gemini API request failed "
                f"after {latency_ms} ms: {exc}"
            ) from exc

        latency_ms = int(
            (
                time.perf_counter()
                - start_time
            )
            * 1000
        )

        content = (
            getattr(
                response,
                "text",
                None,
            )
            or ""
        )

        usage_metadata = getattr(
            response,
            "usage_metadata",
            None,
        )

        prompt_tokens = int(
            getattr(
                usage_metadata,
                "prompt_token_count",
                0,
            )
            or 0
        )

        completion_tokens = int(
            getattr(
                usage_metadata,
                "candidates_token_count",
                0,
            )
            or 0
        )

        total_tokens = int(
            getattr(
                usage_metadata,
                "total_token_count",
                prompt_tokens
                + completion_tokens,
            )
            or 0
        )

        return {
            "content": content,
            "model": settings.GEMINI_MODEL,
            "tokens_used": total_tokens,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "latency_ms": latency_ms,
            "estimated_cost": 0.0,
            "provider": "gemini",
            "fallback_used": False,
            "raw_response": response,
        }

    # ============================================================
    # SIMPLE TEXT
    # ============================================================

    def generate_text(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> str:
        """
        Generate text and return only the content.
        """

        result = self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return result["content"]

    # ============================================================
    # PROVIDER INFORMATION
    # ============================================================

    def get_provider_info(self) -> dict[str, Any]:
        """
        Return the current provider configuration.
        """

        return {
            "primary_provider": (
                self.primary_provider
            ),
            "fallback_provider": (
                self.fallback_provider
            ),
            "gemini_configured": bool(
                settings.GEMINI_API_KEY
            ),
            "groq_configured": bool(
                settings.GROQ_API_KEY
            ),
            "gemini_model": (
                settings.GEMINI_MODEL
            ),
            "groq_model": (
                settings.GROQ_MODEL
            ),
        }

    # ============================================================
    # HEALTH CHECK
    # ============================================================

    def health_check(
        self,
        provider: str | None = None,
    ) -> dict[str, Any]:
        """
        Check a specific provider or both providers.
        """

        providers = (
            [provider.lower()]
            if provider
            else [
                "gemini",
                "groq",
            ]
        )

        results: dict[str, Any] = {}

        for provider_name in providers:

            if provider_name == "groq":

                if not settings.GROQ_API_KEY:
                    results["groq"] = {
                        "available": False,
                        "error": (
                            "GROQ_API_KEY not configured"
                        ),
                    }
                    continue

                try:
                    if self.groq_client is None:
                        self.groq_client = GroqClient()

                    available = (
                        self.groq_client.health_check()
                    )

                    results["groq"] = {
                        "available": available,
                        "model": (
                            settings.GROQ_MODEL
                        ),
                    }

                except Exception as exc:
                    results["groq"] = {
                        "available": False,
                        "error": str(exc),
                    }

            elif provider_name == "gemini":

                if not settings.GEMINI_API_KEY:
                    results["gemini"] = {
                        "available": False,
                        "error": (
                            "GEMINI_API_KEY not configured"
                        ),
                    }
                    continue

                try:
                    response = (
                        self._generate_with_gemini(
                            prompt="Reply with exactly: OK",
                            system_prompt=None,
                            temperature=0,
                            max_tokens=10,
                        )
                    )

                    results["gemini"] = {
                        "available": bool(
                            response["content"]
                        ),
                        "model": (
                            settings.GEMINI_MODEL
                        ),
                    }

                except Exception as exc:
                    results["gemini"] = {
                        "available": False,
                        "error": str(exc),
                    }

            else:
                results[provider_name] = {
                    "available": False,
                    "error": (
                        f"Unsupported provider: "
                        f"{provider_name}"
                    ),
                }

        return results


# ================================================================
# SHARED PROVIDER
# ================================================================

_llm_provider: LLMProvider | None = None


def get_llm_provider() -> LLMProvider:
    """
    Return a shared LLMProvider instance.
    """

    global _llm_provider

    if _llm_provider is None:
        _llm_provider = LLMProvider()

    return _llm_provider