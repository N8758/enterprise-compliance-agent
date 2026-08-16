from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    """
    Shared state passed between LangGraph nodes.

    Every node in the enterprise compliance workflow can read
    from and update this state.
    """

    # ============================================================
    # REQUEST
    # ============================================================

    request_id: str
    user_id: str | None
    query: str

    # ============================================================
    # RETRIEVAL
    # ============================================================

    retrieved_docs: list[dict[str, Any]]
    retrieved_sources: list[dict[str, Any]]
    retrieval_context: str

    # ============================================================
    # RETRIEVAL CONFIDENCE
    # ============================================================

    retrieval_confidence: float
    max_similarity: float
    average_similarity: float
    retrieval_status: str

    # ============================================================
    # GENERATION
    # ============================================================

    draft_answer: str
    final_answer: str

    # ============================================================
    # LLM
    # ============================================================

    model_used: str
    provider_used: str
    prompt_tokens: int
    completion_tokens: int
    tokens_used: int
    estimated_cost: float
    latency_ms: int
    fallback_used: bool

    # ============================================================
    # COMPLIANCE
    # ============================================================

    compliance_flags: list[str]
    compliance_reason: str
    compliance_confidence: float
    is_compliant: bool

    # ============================================================
    # ACTION
    # ============================================================

    action_taken: str | None
    ticket_id: str | None
    escalation_subject: str | None
    escalation_body: str | None

    # ============================================================
    # AUDIT
    # ============================================================

    agents_run: list[str]
    audit_trail: list[dict[str, Any]]

    # ============================================================
    # ERROR / STATUS
    # ============================================================

    status: str
    error: str | None