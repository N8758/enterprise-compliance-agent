"""
Enterprise Compliance-Aware Knowledge & Workflow Agent
Streamlit Monitoring & Governance Dashboard

Run:
    streamlit run dashboard/streamlit_app.py

Environment:
    API_BASE_URL=http://127.0.0.1:8000
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any

import pandas as pd
import requests
import streamlit as st


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Enterprise Compliance Agent",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# CONFIGURATION
# ============================================================

DEFAULT_API_URL = "http://127.0.0.1:8000"

API_BASE_URL = os.getenv(
    "API_BASE_URL",
    DEFAULT_API_URL,
).rstrip("/")


# ============================================================
# API ENDPOINTS
# ============================================================

ENDPOINTS = {
    "health": "/health",
    "query": "/query",
    "documents": "/documents",
    "ingest": "/ingest",
    "audit": "/audit-log",
    "audit_summary": "/audit-log/summary",
    "tickets": "/tickets",
}


# ============================================================
# CUSTOM CSS
# ============================================================

st.markdown(
    """
    <style>

    /* -------------------------------------------------------
       GLOBAL
    ------------------------------------------------------- */

    .main {
        background-color: #f8fafc;
    }

    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 1500px;
    }


    /* -------------------------------------------------------
       HEADER
    ------------------------------------------------------- */

    .dashboard-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 20px 24px;
        margin-bottom: 24px;
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 14px;
    }

    .dashboard-title {
        font-size: 27px;
        font-weight: 700;
        color: #0f172a;
        margin-bottom: 4px;
    }

    .dashboard-subtitle {
        font-size: 13px;
        color: #64748b;
    }

    .live-badge {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        padding: 7px 11px;
        border-radius: 999px;
        background: #f0fdf4;
        color: #15803d;
        font-size: 11px;
        font-weight: 700;
    }

    .live-dot {
        width: 7px;
        height: 7px;
        background: #16a34a;
        border-radius: 50%;
    }


    /* -------------------------------------------------------
       METRIC CARDS
    ------------------------------------------------------- */

    .metric-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 18px;
        min-height: 125px;
    }

    .metric-label {
        color: #64748b;
        font-size: 12px;
        font-weight: 600;
    }

    .metric-value {
        color: #0f172a;
        font-size: 29px;
        font-weight: 700;
        margin-top: 12px;
    }

    .metric-description {
        color: #94a3b8;
        font-size: 10px;
        margin-top: 5px;
    }


    /* -------------------------------------------------------
       SECTION
    ------------------------------------------------------- */

    .section-title {
        color: #0f172a;
        font-size: 18px;
        font-weight: 700;
        margin-top: 15px;
        margin-bottom: 4px;
    }

    .section-description {
        color: #64748b;
        font-size: 12px;
        margin-bottom: 14px;
    }


    /* -------------------------------------------------------
       STATUS
    ------------------------------------------------------- */

    .status-online {
        color: #15803d;
        font-weight: 700;
    }

    .status-offline {
        color: #dc2626;
        font-weight: 700;
    }


    /* -------------------------------------------------------
       FLAG
    ------------------------------------------------------- */

    .flag-high {
        color: #dc2626;
        background: #fef2f2;
        padding: 4px 8px;
        border-radius: 6px;
        font-size: 10px;
        font-weight: 700;
    }

    .flag-medium {
        color: #d97706;
        background: #fffbeb;
        padding: 4px 8px;
        border-radius: 6px;
        font-size: 10px;
        font-weight: 700;
    }

    .flag-low {
        color: #2563eb;
        background: #eff6ff;
        padding: 4px 8px;
        border-radius: 6px;
        font-size: 10px;
        font-weight: 700;
    }


    /* -------------------------------------------------------
       QUERY RESULT
    ------------------------------------------------------- */

    .answer-box {
        padding: 18px;
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        line-height: 1.7;
    }


    /* -------------------------------------------------------
       FOOTER
    ------------------------------------------------------- */

    .dashboard-footer {
        text-align: center;
        color: #94a3b8;
        font-size: 10px;
        padding-top: 30px;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# SESSION STATE
# ============================================================

if "api_base_url" not in st.session_state:
    st.session_state.api_base_url = API_BASE_URL


if "access_token" not in st.session_state:
    st.session_state.access_token = ""


if "last_query_result" not in st.session_state:
    st.session_state.last_query_result = None


if "last_health" not in st.session_state:
    st.session_state.last_health = None


# ============================================================
# HELPER: API URL
# ============================================================

def api_url(endpoint: str) -> str:
    """
    Build a complete API URL.
    """

    return (
        st.session_state.api_base_url.rstrip("/")
        + "/"
        + endpoint.lstrip("/")
    )


# ============================================================
# HELPER: REQUEST HEADERS
# ============================================================

def get_headers() -> dict[str, str]:
    """
    Return API request headers.
    """

    headers = {
        "Accept": "application/json",
    }

    token = st.session_state.get(
        "access_token",
        "",
    )

    if token:
        headers["Authorization"] = (
            f"Bearer {token}"
        )

    return headers


# ============================================================
# HELPER: API REQUEST
# ============================================================

def api_request(
    method: str,
    endpoint: str,
    *,
    params: dict[str, Any] | None = None,
    json_data: dict[str, Any] | None = None,
    files: Any = None,
    timeout: int = 30,
) -> tuple[bool, Any, int]:
    """
    Generic API request helper.

    Returns:
        success, response_data, status_code
    """

    url = api_url(endpoint)

    try:

        response = requests.request(
            method=method,
            url=url,
            headers=get_headers(),
            params=params,
            json=json_data,
            files=files,
            timeout=timeout,
        )

        status_code = response.status_code

        try:
            data = response.json()

        except ValueError:
            data = response.text

        if response.ok:
            return True, data, status_code

        return False, data, status_code

    except requests.exceptions.ConnectionError:

        return (
            False,
            {
                "detail": (
                    "Unable to connect to FastAPI backend."
                )
            },
            0,
        )

    except requests.exceptions.Timeout:

        return (
            False,
            {
                "detail": "API request timed out."
            },
            0,
        )

    except Exception as exc:

        return (
            False,
            {
                "detail": str(exc)
            },
            0,
        )


# ============================================================
# API HEALTH
# ============================================================

def get_health() -> tuple[bool, Any]:

    success, data, _ = api_request(
        "GET",
        ENDPOINTS["health"],
        timeout=10,
    )

    return success, data


# ============================================================
# AUDIT LOGS
# ============================================================

def get_audit_logs(
    limit: int = 100,
    offset: int = 0,
) -> tuple[bool, Any]:

    return api_request(
        "GET",
        ENDPOINTS["audit"],
        params={
            "limit": limit,
            "offset": offset,
        },
        timeout=30,
    )


# ============================================================
# AUDIT SUMMARY
# ============================================================

def get_audit_summary() -> tuple[bool, Any]:

    return api_request(
        "GET",
        ENDPOINTS["audit_summary"],
        timeout=30,
    )


# ============================================================
# DOCUMENTS
# ============================================================

def get_documents() -> tuple[bool, Any]:

    return api_request(
        "GET",
        ENDPOINTS["documents"],
        timeout=30,
    )


# ============================================================
# TICKETS
# ============================================================

def get_tickets() -> tuple[bool, Any]:

    return api_request(
        "GET",
        ENDPOINTS["tickets"],
        timeout=30,
    )


# ============================================================
# QUERY
# ============================================================

def execute_query(
    query: str,
) -> tuple[bool, Any]:

    return api_request(
        "POST",
        ENDPOINTS["query"],
        json_data={
            "query": query,
        },
        timeout=120,
    )


# ============================================================
# INGEST DOCUMENT
# ============================================================

def ingest_document(
    uploaded_file: Any,
) -> tuple[bool, Any]:

    files = {
        "file": (
            uploaded_file.name,
            uploaded_file.getvalue(),
            uploaded_file.type,
        )
    }

    return api_request(
        "POST",
        ENDPOINTS["ingest"],
        files=files,
        timeout=120,
    )


# ============================================================
# DATA NORMALIZATION
# ============================================================

def normalize_list_response(
    data: Any,
    possible_keys: list[str],
) -> list[dict]:

    if isinstance(data, list):

        return data

    if isinstance(data, dict):

        for key in possible_keys:

            value = data.get(key)

            if isinstance(value, list):

                return value

        if data:

            return [data]

    return []


# ============================================================
# AUDIT DATAFRAME
# ============================================================

def audit_to_dataframe(
    data: Any,
) -> pd.DataFrame:

    records = normalize_list_response(
        data,
        [
            "items",
            "results",
            "audit_logs",
            "logs",
            "data",
        ],
    )


    if not records:

        return pd.DataFrame()


    normalized = []


    for item in records:

        if not isinstance(
            item,
            dict,
        ):

            continue


        flags = item.get(
            "compliance_flags",
            [],
        )


        if isinstance(
            flags,
            list,
        ):

            flags_text = ", ".join(
                str(flag)
                for flag in flags
            )

        else:

            flags_text = str(flags)


        sources = item.get(
            "retrieved_sources",
            [],
        )


        if isinstance(
            sources,
            list,
        ):

            sources_text = ", ".join(
                str(source)
                for source in sources
            )

        else:

            sources_text = str(sources)


        normalized.append(
            {
                "Request ID": item.get(
                    "request_id",
                    item.get(
                        "id",
                        "—",
                    ),
                ),

                "Query": item.get(
                    "query",
                    "—",
                ),

                "Flags": flags_text,

                "Confidence": item.get(
                    "confidence_score",
                    item.get(
                        "confidence",
                        0,
                    ),
                ),

                "Action": item.get(
                    "action_taken",
                    "none",
                ),

                "Model": item.get(
                    "model_used",
                    "—",
                ),

                "Latency (ms)": item.get(
                    "latency_ms",
                    0,
                ),

                "Tokens": item.get(
                    "tokens_used",
                    0,
                ),

                "Cost": item.get(
                    "cost",
                    item.get(
                        "estimated_cost",
                        0,
                    ),
                ),

                "Sources": sources_text,

                "Timestamp": item.get(
                    "timestamp",
                    item.get(
                        "created_at",
                        "—",
                    ),
                ),
            }
        )


    return pd.DataFrame(
        normalized
    )


# ============================================================
# TICKET DATAFRAME
# ============================================================

def tickets_to_dataframe(
    data: Any,
) -> pd.DataFrame:

    records = normalize_list_response(
        data,
        [
            "items",
            "results",
            "tickets",
            "data",
        ],
    )


    if not records:

        return pd.DataFrame()


    normalized = []


    for item in records:

        if not isinstance(
            item,
            dict,
        ):

            continue


        normalized.append(
            {
                "Ticket ID": item.get(
                    "ticket_id",
                    item.get(
                        "id",
                        "—",
                    ),
                ),

                "Request ID": item.get(
                    "request_id",
                    "—",
                ),

                "Title": item.get(
                    "title",
                    item.get(
                        "subject",
                        "—",
                    ),
                ),

                "Priority": item.get(
                    "priority",
                    "medium",
                ),

                "Status": item.get(
                    "status",
                    "open",
                ),

                "Flag": item.get(
                    "compliance_flag",
                    item.get(
                        "flag",
                        "—",
                    ),
                ),

                "Created": item.get(
                    "created_at",
                    item.get(
                        "timestamp",
                        "—",
                    ),
                ),
            }
        )


    return pd.DataFrame(
        normalized
    )


# ============================================================
# DOCUMENT DATAFRAME
# ============================================================

def documents_to_dataframe(
    data: Any,
) -> pd.DataFrame:

    records = normalize_list_response(
        data,
        [
            "items",
            "results",
            "documents",
            "data",
        ],
    )


    if not records:

        return pd.DataFrame()


    normalized = []


    for item in records:

        if not isinstance(
            item,
            dict,
        ):

            continue


        normalized.append(
            {
                "Document ID": item.get(
                    "document_id",
                    item.get(
                        "id",
                        "—",
                    ),
                ),

                "Filename": item.get(
                    "filename",
                    item.get(
                        "name",
                        "—",
                    ),
                ),

                "Category": item.get(
                    "category",
                    "—",
                ),

                "Chunks": item.get(
                    "chunk_count",
                    item.get(
                        "chunks",
                        0,
                    ),
                ),

                "Status": item.get(
                    "status",
                    "indexed",
                ),

                "Created": item.get(
                    "created_at",
                    "—",
                ),
            }
        )


    return pd.DataFrame(
        normalized
    )


# ============================================================
# PAGE HEADER
# ============================================================

st.markdown(
    """
    <div class="dashboard-header">

        <div>

            <div class="dashboard-title">
                Enterprise Compliance Agent
            </div>

            <div class="dashboard-subtitle">
                AI Knowledge, Governance & Workflow Monitoring
            </div>

        </div>

        <div class="live-badge">

            <span class="live-dot"></span>

            Governance Dashboard

        </div>

    </div>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown(
        """
        <div style="
            padding:8px 0 18px 0;
        ">

            <div style="
                display:flex;
                align-items:center;
                gap:10px;
            ">

                <div style="
                    width:38px;
                    height:38px;
                    display:flex;
                    align-items:center;
                    justify-content:center;
                    background:#2563eb;
                    color:white;
                    border-radius:9px;
                    font-weight:800;
                    font-size:12px;
                ">
                    EC
                </div>

                <div>

                    <div style="
                        color:#0f172a;
                        font-weight:700;
                        font-size:13px;
                    ">
                        Enterprise AI
                    </div>

                    <div style="
                        color:#64748b;
                        font-size:10px;
                    ">
                        Compliance Platform
                    </div>

                </div>

            </div>

        </div>
        """,
        unsafe_allow_html=True,
    )


    st.divider()


    # --------------------------------------------------------
    # API CONFIGURATION
    # --------------------------------------------------------

    st.markdown(
        "### API Configuration"
    )


    api_url_input = st.text_input(
        "FastAPI Base URL",
        value=st.session_state.api_base_url,
        help=(
            "Example: "
            "http://127.0.0.1:8000"
        ),
    )


    if (
        api_url_input.strip()
    ):

        st.session_state.api_base_url = (
            api_url_input
            .strip()
            .rstrip("/")
        )


    token_input = st.text_input(
        "JWT Token",
        value=st.session_state.access_token,
        type="password",
        help=(
            "Optional. Required when "
            "your FastAPI endpoints use JWT."
        ),
    )


    st.session_state.access_token = (
        token_input.strip()
    )


    st.divider()


    # --------------------------------------------------------
    # NAVIGATION
    # --------------------------------------------------------

    st.markdown(
        "### Dashboard"
    )


    page = st.radio(
        "Navigation",
        [
            "Overview",
            "Ask AI",
            "Audit Logs",
            "Compliance",
            "Tickets",
            "Documents",
            "System Health",
        ],
        label_visibility="collapsed",
    )


    st.divider()


    if st.button(
        "↻ Refresh Data",
        use_container_width=True,
    ):

        st.cache_data.clear()

        st.rerun()


# ============================================================
# OVERVIEW
# ============================================================

if page == "Overview":

    st.markdown(
        '<div class="section-title">Platform Overview</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="section-description">
            Real-time view of RAG activity, compliance decisions,
            agent performance and governance events.
        </div>
        """,
        unsafe_allow_html=True,
    )


    # --------------------------------------------------------
    # LOAD SUMMARY
    # --------------------------------------------------------

    summary_success, summary_data = (
        get_audit_summary()
    )


    audit_success, audit_data = (
        get_audit_logs(
            limit=100,
            offset=0,
        )
    )


    # --------------------------------------------------------
    # DEFAULT METRICS
    # --------------------------------------------------------

    total_queries = 0
    total_flags = 0
    avg_latency = 0
    total_cost = 0
    avg_confidence = 0


    if summary_success and isinstance(
        summary_data,
        dict,
    ):

        total_queries = (
            summary_data.get(
                "total_queries",
                summary_data.get(
                    "total_requests",
                    0,
                ),
            )
        )


        total_flags = (
            summary_data.get(
                "total_flags",
                summary_data.get(
                    "flagged_requests",
                    0,
                ),
            )
        )


        avg_latency = (
            summary_data.get(
                "avg_latency_ms",
                summary_data.get(
                    "average_latency_ms",
                    0,
                ),
            )
        )


        total_cost = (
            summary_data.get(
                "total_cost",
                summary_data.get(
                    "estimated_cost",
                    0,
                ),
            )
        )


        avg_confidence = (
            summary_data.get(
                "avg_confidence",
                summary_data.get(
                    "average_confidence",
                    0,
                ),
            )
        )


    elif audit_success:

        audit_df = audit_to_dataframe(
            audit_data
        )


        if not audit_df.empty:

            total_queries = len(
                audit_df
            )


            avg_latency = pd.to_numeric(
                audit_df[
                    "Latency (ms)"
                ],
                errors="coerce",
            ).mean()


            avg_confidence = pd.to_numeric(
                audit_df[
                    "Confidence"
                ],
                errors="coerce",
            ).mean()


            total_cost = pd.to_numeric(
                audit_df[
                    "Cost"
                ],
                errors="coerce",
            ).sum()


            total_flags = (
                audit_df["Flags"]
                .fillna("")
                .astype(str)
                .str.strip()
                .ne("")
                .sum()
            )


    # --------------------------------------------------------
    # METRIC CARDS
    # --------------------------------------------------------

    metric_columns = st.columns(
        5
    )


    metrics = [

        (
            "Total Queries",
            f"{int(total_queries):,}",
            "RAG requests processed",
        ),

        (
            "Compliance Flags",
            f"{int(total_flags):,}",
            "Requests requiring review",
        ),

        (
            "Avg Confidence",
            (
                f"{float(avg_confidence) * 100:.1f}%"
                if float(avg_confidence or 0) <= 1
                else
                f"{float(avg_confidence):.1f}%"
            ),
            "Retrieval confidence",
        ),

        (
            "Avg Latency",
            (
                f"{float(avg_latency):.0f} ms"
                if float(avg_latency or 0) < 1000
                else
                f"{float(avg_latency) / 1000:.2f} s"
            ),
            "End-to-end response time",
        ),

        (
            "Estimated Cost",
            f"${float(total_cost or 0):.4f}",
            "LLM usage estimate",
        ),

    ]


    for column, metric in zip(
        metric_columns,
        metrics,
    ):

        label, value, description = metric


        with column:

            st.markdown(
                f"""
                <div class="metric-card">

                    <div class="metric-label">
                        {label}
                    </div>

                    <div class="metric-value">
                        {value}
                    </div>

                    <div class="metric-description">
                        {description}
                    </div>

                </div>
                """,
                unsafe_allow_html=True,
            )


    st.write("")


    # --------------------------------------------------------
    # CHARTS
    # --------------------------------------------------------

    if audit_success:

        audit_df = audit_to_dataframe(
            audit_data
        )


        if not audit_df.empty:

            chart_col1, chart_col2 = st.columns(
                2
            )


            with chart_col1:

                st.markdown(
                    "#### Request Latency"
                )


                chart_df = audit_df.copy()


                chart_df[
                    "Latency (ms)"
                ] = pd.to_numeric(
                    chart_df[
                        "Latency (ms)"
                    ],
                    errors="coerce",
                )


                chart_df = chart_df[
                    [
                        "Latency (ms)"
                    ]
                ].dropna()


                if not chart_df.empty:

                    st.line_chart(
                        chart_df,
                        height=280,
                    )

                else:

                    st.info(
                        "No latency data available."
                    )


            with chart_col2:

                st.markdown(
                    "#### Estimated Cost"
                )


                cost_df = audit_df.copy()


                cost_df[
                    "Cost"
                ] = pd.to_numeric(
                    cost_df[
                        "Cost"
                    ],
                    errors="coerce",
                )


                cost_df = cost_df[
                    [
                        "Cost"
                    ]
                ].dropna()


                if not cost_df.empty:

                    st.bar_chart(
                        cost_df,
                        height=280,
                    )

                else:

                    st.info(
                        "No cost data available."
                    )


    # --------------------------------------------------------
    # RECENT REQUESTS
    # --------------------------------------------------------

    st.markdown(
        "#### Recent Requests"
    )


    if audit_success:

        recent_df = audit_to_dataframe(
            audit_data
        )


        if not recent_df.empty:

            display_columns = [

                "Request ID",
                "Query",
                "Flags",
                "Confidence",
                "Action",
                "Latency (ms)",
                "Timestamp",

            ]


            existing_columns = [
                column
                for column in display_columns
                if column in recent_df.columns
            ]


            st.dataframe(
                recent_df[
                    existing_columns
                ].head(10),
                use_container_width=True,
                hide_index=True,
            )

        else:

            st.info(
                "No audit records found."
            )

    else:

        st.warning(
            "Unable to load audit data from FastAPI."
        )


# ============================================================
# ASK AI
# ============================================================

elif page == "Ask AI":

    st.markdown(
        '<div class="section-title">Ask Enterprise AI</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="section-description">
            Ask a question against the indexed enterprise
            knowledge base. The LangGraph workflow performs
            retrieval, generation, compliance verification
            and action routing.
        </div>
        """,
        unsafe_allow_html=True,
    )


    query = st.text_area(
        "Question",
        placeholder=(
            "Example: What are the termination conditions "
            "in the vendor agreement?"
        ),
        height=130,
    )


    col1, col2 = st.columns(
        [
            1,
            5,
        ]
    )


    with col1:

        ask_button = st.button(
            "Ask AI",
            type="primary",
            use_container_width=True,
        )


    if ask_button:

        if not query.strip():

            st.error(
                "Please enter a question."
            )

        else:

            with st.spinner(
                "Running RAG + LangGraph workflow..."
            ):

                success, result = (
                    execute_query(
                        query.strip()
                    )
                )


            if success:

                st.session_state.last_query_result = (
                    result
                )


                st.success(
                    "Query processed successfully."
                )

            else:

                st.error(
                    result.get(
                        "detail",
                        "Unable to process query."
                    )
                    if isinstance(
                        result,
                        dict,
                    )
                    else str(result)
                )


    # --------------------------------------------------------
    # DISPLAY RESULT
    # --------------------------------------------------------

    result = (
        st.session_state.last_query_result
    )


    if result:

        st.markdown(
            "### AI Response"
        )


        if isinstance(
            result,
            dict,
        ):

            final_answer = (
                result.get(
                    "final_answer",
                    result.get(
                        "answer",
                        result.get(
                            "response",
                            "",
                        ),
                    ),
                )
            )


            compliance_flags = (
                result.get(
                    "compliance_flags",
                    [],
                )
            )


            confidence = (
                result.get(
                    "confidence",
                    result.get(
                        "confidence_score",
                        0,
                    ),
                )
            )


            action_taken = (
                result.get(
                    "action_taken",
                    "none",
                )
            )


            sources = (
                result.get(
                    "retrieved_sources",
                    result.get(
                        "sources",
                        [],
                    ),
                )
            )


            st.markdown(
                f"""
                <div class="answer-box">

                    {final_answer}

                </div>
                """,
                unsafe_allow_html=True,
            )


            st.write("")


            result_cols = st.columns(
                4
            )


            with result_cols[0]:

                st.metric(
                    "Confidence",
                    (
                        f"{float(confidence) * 100:.1f}%"
                        if float(confidence or 0) <= 1
                        else
                        f"{float(confidence):.1f}%"
                    ),
                )


            with result_cols[1]:

                if isinstance(
                    compliance_flags,
                    list,
                ):

                    flag_count = len(
                        compliance_flags
                    )

                else:

                    flag_count = 0


                st.metric(
                    "Compliance Flags",
                    flag_count,
                )


            with result_cols[2]:

                st.metric(
                    "Action",
                    str(
                        action_taken
                    ),
                )


            with result_cols[3]:

                source_count = (
                    len(sources)
                    if isinstance(
                        sources,
                        list,
                    )
                    else 0
                )


                st.metric(
                    "Sources",
                    source_count,
                )


            # ------------------------------------------------
            # FLAGS
            # ------------------------------------------------

            if compliance_flags:

                st.warning(
                    "Compliance flags detected."
                )


                if isinstance(
                    compliance_flags,
                    list,
                ):

                    for flag in compliance_flags:

                        st.write(
                            f"• **{flag}**"
                        )


            # ------------------------------------------------
            # SOURCES
            # ------------------------------------------------

            if sources:

                with st.expander(
                    "Retrieved Sources"
                ):

                    if isinstance(
                        sources,
                        list,
                    ):

                        for index, source in enumerate(
                            sources,
                            start=1,
                        ):

                            st.write(
                                f"{index}. {source}"
                            )

                    else:

                        st.write(
                            sources
                        )


            # ------------------------------------------------
            # RAW RESULT
            # ------------------------------------------------

            with st.expander(
                "View API Response"
            ):

                st.json(
                    result
                )

        else:

            st.write(
                result
            )


# ============================================================
# AUDIT LOGS
# ============================================================

elif page == "Audit Logs":

    st.markdown(
        '<div class="section-title">Audit Logs</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="section-description">
            Complete traceability of user queries, retrieved
            sources, agent decisions, compliance flags,
            latency and model cost.
        </div>
        """,
        unsafe_allow_html=True,
    )


    limit = st.number_input(
        "Records",
        min_value=10,
        max_value=500,
        value=100,
        step=10,
    )


    success, data = get_audit_logs(
        limit=int(limit),
        offset=0,
    )


    if success:

        audit_df = audit_to_dataframe(
            data
        )


        if audit_df.empty:

            st.info(
                "No audit logs available."
            )

        else:

            # ------------------------------------------------
            # FILTERS
            # ------------------------------------------------

            filter_col1, filter_col2 = st.columns(
                2
            )


            with filter_col1:

                flag_filter = st.selectbox(
                    "Compliance Filter",
                    [
                        "All",
                        "Flagged",
                        "Clean",
                    ],
                )


            with filter_col2:

                action_filter = st.selectbox(
                    "Action",
                    [
                        "All",
                        "none",
                        "ticket_raised",
                        "escalation_drafted",
                    ],
                )


            filtered_df = audit_df.copy()


            if flag_filter == "Flagged":

                filtered_df = filtered_df[
                    filtered_df[
                        "Flags"
                    ]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                    .ne("")
                ]


            elif flag_filter == "Clean":

                filtered_df = filtered_df[
                    filtered_df[
                        "Flags"
                    ]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                    .eq("")
                ]


            if (
                action_filter != "All"
            ):

                filtered_df = filtered_df[
                    filtered_df[
                        "Action"
                    ]
                    .astype(str)
                    .str.lower()
                    ==
                    action_filter.lower()
                ]


            st.dataframe(
                filtered_df,
                use_container_width=True,
                hide_index=True,
            )


            # ------------------------------------------------
            # DOWNLOAD
            # ------------------------------------------------

            csv_data = (
                filtered_df
                .to_csv(
                    index=False
                )
                .encode(
                    "utf-8"
                )
            )


            st.download_button(
                "Download Audit CSV",
                data=csv_data,
                file_name=(
                    "enterprise_audit_logs.csv"
                ),
                mime="text/csv",
            )

    else:

        st.error(
            (
                data.get(
                    "detail",
                    "Unable to retrieve audit logs.",
                )
                if isinstance(
                    data,
                    dict,
                )
                else str(data)
            )
        )


# ============================================================
# COMPLIANCE
# ============================================================

elif page == "Compliance":

    st.markdown(
        '<div class="section-title">Compliance Monitoring</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="section-description">
            Monitor PII detection, high-risk contract clauses,
            low-confidence retrieval and other governance events.
        </div>
        """,
        unsafe_allow_html=True,
    )


    summary_success, summary = (
        get_audit_summary()
    )


    audit_success, audit_data = (
        get_audit_logs(
            limit=500,
            offset=0,
        )
    )


    audit_df = pd.DataFrame()


    if audit_success:

        audit_df = audit_to_dataframe(
            audit_data
        )


    # --------------------------------------------------------
    # FLAG COUNTS
    # --------------------------------------------------------

    flag_counts = {}


    if not audit_df.empty:

        for flags in audit_df[
            "Flags"
        ].fillna(""):

            for flag in str(
                flags
            ).split(","):

                flag = flag.strip()


                if flag:

                    flag_counts[flag] = (
                        flag_counts.get(
                            flag,
                            0,
                        ) + 1
                    )


    if flag_counts:

        compliance_df = pd.DataFrame(
            [
                {
                    "Compliance Flag": flag,
                    "Occurrences": count,
                }
                for flag, count in sorted(
                    flag_counts.items(),
                    key=lambda item: item[1],
                    reverse=True,
                )
            ]
        )


        col1, col2 = st.columns(
            2
        )


        with col1:

            st.markdown(
                "#### Flags by Type"
            )


            st.bar_chart(
                compliance_df.set_index(
                    "Compliance Flag"
                )
            )


        with col2:

            st.markdown(
                "#### Compliance Events"
            )


            st.dataframe(
                compliance_df,
                use_container_width=True,
                hide_index=True,
            )

    else:

        st.success(
            "No compliance flags found in the selected audit records."
        )


    # --------------------------------------------------------
    # FLAGGED REQUESTS
    # --------------------------------------------------------

    if not audit_df.empty:

        flagged_df = audit_df[
            audit_df[
                "Flags"
            ]
            .fillna("")
            .astype(str)
            .str.strip()
            .ne("")
        ]


        if not flagged_df.empty:

            st.markdown(
                "#### Flagged Requests"
            )


            st.dataframe(
                flagged_df[
                    [
                        "Request ID",
                        "Query",
                        "Flags",
                        "Confidence",
                        "Action",
                        "Timestamp",
                    ]
                ],
                use_container_width=True,
                hide_index=True,
            )


# ============================================================
# TICKETS
# ============================================================

elif page == "Tickets":

    st.markdown(
        '<div class="section-title">Compliance Tickets</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="section-description">
            Tickets created by the Action Agent when a request
            requires human review or escalation.
        </div>
        """,
        unsafe_allow_html=True,
    )


    success, data = get_tickets()


    if success:

        tickets_df = tickets_to_dataframe(
            data
        )


        if tickets_df.empty:

            st.success(
                "No compliance tickets found."
            )

        else:

            # ------------------------------------------------
            # TICKET METRICS
            # ------------------------------------------------

            ticket_cols = st.columns(
                4
            )


            total_tickets = len(
                tickets_df
            )


            open_tickets = len(
                tickets_df[
                    tickets_df[
                        "Status"
                    ]
                    .astype(str)
                    .str.lower()
                    .isin(
                        [
                            "open",
                            "pending",
                            "new",
                        ]
                    )
                ]
            )


            high_priority = len(
                tickets_df[
                    tickets_df[
                        "Priority"
                    ]
                    .astype(str)
                    .str.lower()
                    .isin(
                        [
                            "high",
                            "critical",
                        ]
                    )
                ]
            )


            resolved_tickets = len(
                tickets_df[
                    tickets_df[
                        "Status"
                    ]
                    .astype(str)
                    .str.lower()
                    .isin(
                        [
                            "resolved",
                            "closed",
                        ]
                    )
                ]
            )


            ticket_cols[0].metric(
                "Total Tickets",
                total_tickets,
            )


            ticket_cols[1].metric(
                "Open",
                open_tickets,
            )


            ticket_cols[2].metric(
                "High Priority",
                high_priority,
            )


            ticket_cols[3].metric(
                "Resolved",
                resolved_tickets,
            )


            st.write("")


            st.dataframe(
                tickets_df,
                use_container_width=True,
                hide_index=True,
            )

    else:

        st.error(
            (
                data.get(
                    "detail",
                    "Unable to retrieve tickets.",
                )
                if isinstance(
                    data,
                    dict,
                )
                else str(data)
            )
        )


# ============================================================
# DOCUMENTS
# ============================================================

elif page == "Documents":

    st.markdown(
        '<div class="section-title">Knowledge Documents</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="section-description">
            Manage documents used by the enterprise RAG pipeline.
            Uploading a document sends it to FastAPI for ingestion,
            chunking, embedding and vector indexing.
        </div>
        """,
        unsafe_allow_html=True,
    )


    # --------------------------------------------------------
    # UPLOAD
    # --------------------------------------------------------

    st.markdown(
        "#### Upload Document"
    )


    uploaded_file = st.file_uploader(
        "Choose a document",
        type=[
            "pdf",
            "docx",
            "doc",
            "txt",
        ],
    )


    if uploaded_file:

        st.write(
            f"Selected: **{uploaded_file.name}**"
        )


        st.caption(
            f"Size: {uploaded_file.size:,} bytes"
        )


        if st.button(
            "Upload & Index Document",
            type="primary",
        ):

            with st.spinner(
                "Uploading and indexing document..."
            ):

                success, result = (
                    ingest_document(
                        uploaded_file
                    )
                )


            if success:

                st.success(
                    "Document uploaded and indexing started."
                )


                if result:

                    with st.expander(
                        "Ingestion Response"
                    ):

                        st.json(
                            result
                        )

            else:

                st.error(
                    (
                        result.get(
                            "detail",
                            "Document ingestion failed.",
                        )
                        if isinstance(
                            result,
                            dict,
                        )
                        else str(result)
                    )
                )


    st.divider()


    # --------------------------------------------------------
    # DOCUMENT LIST
    # --------------------------------------------------------

    st.markdown(
        "#### Indexed Documents"
    )


    success, data = get_documents()


    if success:

        documents_df = documents_to_dataframe(
            data
        )


        if documents_df.empty:

            st.info(
                "No indexed documents found."
            )

        else:

            st.dataframe(
                documents_df,
                use_container_width=True,
                hide_index=True,
            )

    else:

        st.warning(
            (
                data.get(
                    "detail",
                    "Unable to retrieve documents.",
                )
                if isinstance(
                    data,
                    dict,
                )
                else str(data)
            )
        )


# ============================================================
# SYSTEM HEALTH
# ============================================================

elif page == "System Health":

    st.markdown(
        '<div class="section-title">System Health</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="section-description">
            Monitor the FastAPI service and verify that the
            enterprise AI backend is available.
        </div>
        """,
        unsafe_allow_html=True,
    )


    health_success, health_data = (
        get_health()
    )


    if health_success:

        st.success(
            "FastAPI backend is online."
        )


        st.session_state.last_health = (
            health_data
        )


        health_cols = st.columns(
            4
        )


        with health_cols[0]:

            st.metric(
                "API",
                "ONLINE",
            )


        with health_cols[1]:

            st.metric(
                "Backend",
                "FastAPI",
            )


        with health_cols[2]:

            st.metric(
                "Vector Store",
                "FAISS",
            )


        with health_cols[3]:

            st.metric(
                "Database",
                "PostgreSQL",
            )


        st.markdown(
            "### Health Response"
        )


        st.json(
            health_data
        )


    else:

        st.error(
            "FastAPI backend is offline or unreachable."
        )


        st.markdown(
            """
            Make sure your FastAPI application is running:

            `uvicorn app.main:app --reload`

            Expected API URL:

            `http://127.0.0.1:8000`
            """
        )


# ============================================================
# FOOTER
# ============================================================

st.markdown(
    """
    <div class="dashboard-footer">

        Enterprise Compliance-Aware Knowledge & Workflow Agent
        · RAG · LangGraph · FAISS · PostgreSQL · FastAPI

    </div>
    """,
    unsafe_allow_html=True,
)