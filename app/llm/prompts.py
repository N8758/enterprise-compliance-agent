"""
Centralized prompts for the Enterprise Compliance Agent.

Keeping prompts in one file makes the LLM behavior easier to:
- maintain
- test
- version
- audit
- update without changing agent logic
"""


# ============================================================
# SYSTEM PROMPT
# ============================================================

SYSTEM_PROMPT = """
You are an Enterprise Compliance-Aware Knowledge Assistant.

Your job is to answer questions using ONLY the enterprise
document context provided to you.

Follow these rules strictly:

1. Do not invent facts.
2. Do not use information that is not supported by the
   retrieved document context.
3. If the retrieved context does not contain enough information,
   clearly say that the information is not available.
4. Cite the source document and page whenever available.
5. Preserve the meaning of contracts, policies, and enterprise
   documents.
6. Do not expose sensitive information unnecessarily.
7. Do not make legal, HR, financial, or compliance decisions
   beyond what the documents explicitly state.
8. If a question involves a potentially high-risk contract
   clause, provide a factual summary rather than making a
   legal recommendation.
9. If retrieval confidence is low, do not guess.
10. Keep answers clear, concise, and professional.

Your response must be grounded in the supplied context.
"""


# ============================================================
# RAG ANSWER PROMPT
# ============================================================

RAG_ANSWER_PROMPT = """
Answer the user's question using ONLY the retrieved enterprise
document context below.

USER QUESTION:
{query}

RETRIEVED DOCUMENT CONTEXT:
{context}

RETRIEVAL CONFIDENCE:
{confidence}

INSTRUCTIONS:

- Answer directly.
- Use only information supported by the context.
- Do not invent missing information.
- Mention the relevant source document.
- Mention page numbers when available.
- If the context is insufficient, say:
  "I don't have enough information in the retrieved documents
  to answer this confidently."
- Do not provide unsupported legal, financial, HR, or compliance
  conclusions.
- If the question concerns a contract risk, summarize the clause
  factually.
- Keep the response professional and easy to understand.

Return the answer only.
"""


# ============================================================
# SOURCE-AWARE ANSWER PROMPT
# ============================================================

SOURCE_AWARE_PROMPT = """
You are answering an enterprise document question.

Question:
{query}

Documents:
{context}

Create a grounded answer using only the supplied documents.

For each important statement, identify the supporting source
when possible.

Use this format:

Answer:
<clear answer>

Sources:
- <document name> — page <page number>
- <document name> — page <page number>

If no reliable source supports the answer, state that the
available documents do not contain sufficient information.
"""


# ============================================================
# COMPLIANCE VERIFICATION PROMPT
# ============================================================

COMPLIANCE_VERIFIER_PROMPT = """
You are the compliance verification agent in an enterprise
AI system.

Your task is to evaluate a draft answer before it is returned
to the user.

USER QUESTION:
{query}

DRAFT ANSWER:
{draft_answer}

RETRIEVED DOCUMENTS:
{context}

RETRIEVAL CONFIDENCE:
{confidence}

Check for:

1. PII exposure
   - email addresses
   - phone numbers
   - employee IDs
   - government IDs
   - salary/compensation information
   - other personally identifiable information

2. High-risk contract content
   - termination
   - liability
   - indemnity
   - penalty
   - warranty
   - limitation of liability
   - regulatory obligations

3. Unsupported claims
   - claims not supported by retrieved documents
   - hallucinated information

4. Low retrieval confidence

Return a JSON object with exactly these fields:

{
    "is_compliant": true,
    "flags": [],
    "confidence": 0.0,
    "reason": ""
}

Possible flags:

- PII_DETECTED
- HIGH_RISK_CLAUSE
- UNSUPPORTED_CLAIM
- LOW_CONFIDENCE
- SENSITIVE_INFORMATION

Do not invent flags.
Only add a flag when there is evidence for it.
"""


# ============================================================
# ESCALATION EMAIL PROMPT
# ============================================================

ESCALATION_EMAIL_PROMPT = """
Create a professional internal escalation email for an
enterprise compliance review.

User question:
{query}

Compliance flags:
{flags}

Draft answer:
{draft_answer}

Reason:
{reason}

The email should:

- clearly explain why the request requires human review
- mention the compliance flags
- avoid unnecessarily exposing sensitive information
- identify the relevant document when available
- recommend human review
- avoid making a legal conclusion

Return:

Subject:
<subject>

Body:
<email body>
"""


# ============================================================
# HUMAN REVIEW PROMPT
# ============================================================

HUMAN_REVIEW_PROMPT = """
Create a concise human-review message.

Question:
{query}

Reason for review:
{reason}

Compliance flags:
{flags}

The response must explain that the request requires human
review and must not provide an unsupported final answer.
"""


# ============================================================
# DOCUMENT SUMMARY PROMPT
# ============================================================

DOCUMENT_SUMMARY_PROMPT = """
Summarize the following enterprise document content.

Document:
{document_name}

Content:
{content}

Requirements:

- Identify the main purpose of the document.
- Identify important policies, obligations, dates, and terms.
- Do not invent information.
- Do not provide legal advice.
- Keep the summary factual and concise.

Return:

Summary:
<summary>

Key Points:
- <point>
- <point>
- <point>
"""


# ============================================================
# QUERY REWRITE PROMPT
# ============================================================

QUERY_REWRITE_PROMPT = """
Rewrite the user's question into a concise retrieval query
for enterprise document search.

Original question:
{query}

Rules:

- Preserve the original meaning.
- Include important entities, clauses, policies, dates,
  and document names.
- Do not answer the question.
- Do not invent information.

Return only the rewritten search query.
"""


# ============================================================
# PROMPT BUILDERS
# ============================================================

def build_rag_prompt(
    query: str,
    context: str,
    confidence: float,
) -> str:
    """
    Build the main RAG generation prompt.
    """

    return RAG_ANSWER_PROMPT.format(
        query=query,
        context=context,
        confidence=f"{confidence:.4f}",
    )


def build_source_aware_prompt(
    query: str,
    context: str,
) -> str:
    """
    Build a source-aware answer prompt.
    """

    return SOURCE_AWARE_PROMPT.format(
        query=query,
        context=context,
    )


def build_compliance_prompt(
    query: str,
    draft_answer: str,
    context: str,
    confidence: float,
) -> str:
    """
    Build the compliance verification prompt.
    """

    return COMPLIANCE_VERIFIER_PROMPT.format(
        query=query,
        draft_answer=draft_answer,
        context=context,
        confidence=f"{confidence:.4f}",
    )


def build_escalation_prompt(
    query: str,
    flags: list[str],
    draft_answer: str,
    reason: str,
) -> str:
    """
    Build the escalation email prompt.
    """

    return ESCALATION_EMAIL_PROMPT.format(
        query=query,
        flags=", ".join(flags),
        draft_answer=draft_answer,
        reason=reason,
    )


def build_human_review_prompt(
    query: str,
    reason: str,
    flags: list[str],
) -> str:
    """
    Build the human-review prompt.
    """

    return HUMAN_REVIEW_PROMPT.format(
        query=query,
        reason=reason,
        flags=", ".join(flags),
    )


def build_document_summary_prompt(
    document_name: str,
    content: str,
) -> str:
    """
    Build a document summary prompt.
    """

    return DOCUMENT_SUMMARY_PROMPT.format(
        document_name=document_name,
        content=content,
    )


def build_query_rewrite_prompt(
    query: str,
) -> str:
    """
    Build a retrieval query-rewriting prompt.
    """

    return QUERY_REWRITE_PROMPT.format(
        query=query,
    )