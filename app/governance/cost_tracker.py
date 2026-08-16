"""
LLM cost and performance tracker.

This module tracks:

- model/provider
- prompt tokens
- completion tokens
- total tokens
- estimated cost
- latency
- fallback usage

The tracker is provider-independent so it can work with
Gemini and Groq.

IMPORTANT:
Pricing values below are configurable estimates for portfolio/demo
purposes. Update them with the current provider pricing before
using the system for real billing.
"""

from dataclasses import dataclass
from typing import Any


# ============================================================
# MODEL PRICING
# ============================================================

# Price is expressed as USD per 1,000,000 tokens.
#
# Keep these values configurable because provider pricing
# can change.

MODEL_PRICING: dict[str, dict[str, float]] = {
    # --------------------------------------------------------
    # Gemini
    # --------------------------------------------------------

    "gemini-2.0-flash": {
        "input_per_million": 0.10,
        "output_per_million": 0.40,
    },

    "gemini-2.5-flash": {
        "input_per_million": 0.30,
        "output_per_million": 2.50,
    },

    # --------------------------------------------------------
    # Groq / Llama
    # --------------------------------------------------------

    "llama-3.1-8b-instant": {
        "input_per_million": 0.05,
        "output_per_million": 0.08,
    },

    "llama-3.1-70b-versatile": {
        "input_per_million": 0.59,
        "output_per_million": 0.79,
    },

    # Generic fallback.
    "default": {
        "input_per_million": 0.0,
        "output_per_million": 0.0,
    },
}


# ============================================================
# COST DATA CLASS
# ============================================================

@dataclass
class CostRecord:
    """
    Represents cost and performance information for one LLM call.
    """

    provider: str
    model: str

    prompt_tokens: int = 0
    completion_tokens: int = 0

    latency_ms: int = 0

    fallback_used: bool = False

    input_cost: float = 0.0
    output_cost: float = 0.0
    total_cost: float = 0.0

    @property
    def total_tokens(self) -> int:
        """
        Return total token usage.
        """

        return (
            self.prompt_tokens
            + self.completion_tokens
        )

    def to_dict(self) -> dict[str, Any]:
        """
        Convert the record into a dictionary.
        """

        return {
            "provider": self.provider,
            "model": self.model,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "tokens_used": self.total_tokens,
            "latency_ms": self.latency_ms,
            "fallback_used": self.fallback_used,
            "input_cost": self.input_cost,
            "output_cost": self.output_cost,
            "estimated_cost": self.total_cost,
        }


# ============================================================
# COST TRACKER
# ============================================================

class CostTracker:
    """
    Calculate and track LLM usage cost.
    """

    def __init__(
        self,
        pricing: dict[str, dict[str, float]] | None = None,
    ) -> None:

        self.pricing = (
            pricing
            or MODEL_PRICING
        )

    # ========================================================
    # CALCULATE COST
    # ========================================================

    def calculate_cost(
        self,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
    ) -> dict[str, float]:
        """
        Calculate estimated LLM cost.

        Args:
            model:
                Model name.

            prompt_tokens:
                Input tokens.

            completion_tokens:
                Output tokens.

        Returns:
            Dictionary containing input, output and total cost.
        """

        prompt_tokens = max(
            0,
            int(prompt_tokens or 0),
        )

        completion_tokens = max(
            0,
            int(completion_tokens or 0),
        )

        pricing = self._get_pricing(
            model
        )

        input_price = float(
            pricing.get(
                "input_per_million",
                0.0,
            )
        )

        output_price = float(
            pricing.get(
                "output_per_million",
                0.0,
            )
        )

        input_cost = (
            prompt_tokens
            / 1_000_000
        ) * input_price

        output_cost = (
            completion_tokens
            / 1_000_000
        ) * output_price

        total_cost = (
            input_cost
            + output_cost
        )

        return {
            "input_cost": round(
                input_cost,
                8,
            ),
            "output_cost": round(
                output_cost,
                8,
            ),
            "total_cost": round(
                total_cost,
                8,
            ),
        }

    # ========================================================
    # CREATE RECORD
    # ========================================================

    def create_record(
        self,
        provider: str,
        model: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        latency_ms: int = 0,
        fallback_used: bool = False,
    ) -> CostRecord:
        """
        Create a complete cost record.
        """

        costs = self.calculate_cost(
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )

        return CostRecord(
            provider=provider,
            model=model,
            prompt_tokens=max(
                0,
                int(prompt_tokens or 0),
            ),
            completion_tokens=max(
                0,
                int(completion_tokens or 0),
            ),
            latency_ms=max(
                0,
                int(latency_ms or 0),
            ),
            fallback_used=bool(
                fallback_used
            ),
            input_cost=costs[
                "input_cost"
            ],
            output_cost=costs[
                "output_cost"
            ],
            total_cost=costs[
                "total_cost"
            ],
        )

    # ========================================================
    # ADD COST TO STATE
    # ========================================================

    def enrich_state(
        self,
        state: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Calculate cost from AgentState and return an updated copy.

        This is useful inside LangGraph nodes.
        """

        model = str(
            state.get(
                "model_used",
                "",
            )
            or ""
        )

        provider = str(
            state.get(
                "provider_used",
                "",
            )
            or ""
        )

        prompt_tokens = int(
            state.get(
                "prompt_tokens",
                0,
            )
            or 0
        )

        completion_tokens = int(
            state.get(
                "completion_tokens",
                0,
            )
            or 0
        )

        latency_ms = int(
            state.get(
                "latency_ms",
                0,
            )
            or 0
        )

        fallback_used = bool(
            state.get(
                "fallback_used",
                False,
            )
        )

        record = self.create_record(
            provider=provider,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            latency_ms=latency_ms,
            fallback_used=fallback_used,
        )

        return {
            **state,
            "tokens_used": record.total_tokens,
            "estimated_cost": record.total_cost,
        }

    # ========================================================
    # GET PRICING
    # ========================================================

    def get_model_pricing(
        self,
        model: str,
    ) -> dict[str, float]:
        """
        Return configured pricing for a model.
        """

        return dict(
            self._get_pricing(
                model
            )
        )

    # ========================================================
    # HELPERS
    # ========================================================

    def _get_pricing(
        self,
        model: str,
    ) -> dict[str, float]:
        """
        Find pricing for the model.

        Supports exact model names and a default fallback.
        """

        if model in self.pricing:
            return self.pricing[
                model
            ]

        model_lower = model.lower()

        for configured_model, pricing in (
            self.pricing.items()
        ):

            if (
                configured_model.lower()
                in model_lower
            ):
                return pricing

        return self.pricing.get(
            "default",
            {
                "input_per_million": 0.0,
                "output_per_million": 0.0,
            },
        )


# ============================================================
# SHARED INSTANCE
# ============================================================

_cost_tracker: CostTracker | None = None


def get_cost_tracker() -> CostTracker:
    """
    Return a shared CostTracker instance.
    """

    global _cost_tracker

    if _cost_tracker is None:
        _cost_tracker = CostTracker()

    return _cost_tracker


# ============================================================
# CONVENIENCE FUNCTIONS
# ============================================================

def calculate_llm_cost(
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
) -> float:
    """
    Return only the total estimated cost.
    """

    result = (
        get_cost_tracker()
        .calculate_cost(
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )
    )

    return result[
        "total_cost"
    ]


def create_cost_record(
    provider: str,
    model: str,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    latency_ms: int = 0,
    fallback_used: bool = False,
) -> CostRecord:
    """
    Convenience function for creating a cost record.
    """

    return (
        get_cost_tracker()
        .create_record(
            provider=provider,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            latency_ms=latency_ms,
            fallback_used=fallback_used,
        )
    )