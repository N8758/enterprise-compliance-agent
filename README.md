# Enterprise Compliance Agent

An AI-powered enterprise compliance and document intelligence platform designed to help organizations securely process business documents, retrieve relevant information, identify compliance risks, and route sensitive or uncertain cases to human reviewers.

The platform combines:

- Enterprise document ingestion
- PDF/DOCX/TXT processing
- Text extraction and chunking
- Semantic embeddings
- FAISS vector search
- PostgreSQL metadata storage
- AI/LLM processing
- Compliance verification
- Human-review ticket management
- Role-based access control
- Audit logging
- System health and readiness monitoring

---

# 1. Project Overview

The Enterprise Compliance Agent is designed around a human-in-the-loop compliance workflow.

The system allows enterprise users to upload approved documents into a controlled knowledge base.

The uploaded documents are processed through an ingestion pipeline:

    Document Upload
          |
          v
    File Validation
          |
          v
    Text Extraction
          |
          v
    Text Chunking
          |
          v
    Embedding Generation
          |
          v
    FAISS Vector Index
          |
          v
    PostgreSQL Metadata
          |
          v
    Compliance / AI Processing
          |
          v
    Compliance Verification
          |
          +----------------------+
          |                      |
          | Safe / Supported     | Risk / Uncertain
          v                      v
       Response             Human Review Ticket
                                 |
                                 v
                        Analyst / Reviewer
                                 |
                                 v
                           Resolution
                                 |
                                 v
                            Audit Log

The purpose is not simply to generate an AI answer.

The purpose is to provide a controlled enterprise workflow where AI processing can be combined with compliance checks and human review.

---

# 2. Main Goals

The system is designed to provide the following capabilities:

1. Secure enterprise document ingestion.
2. Searchable document knowledge base.
3. Semantic retrieval using embeddings.
4. AI-assisted compliance analysis.
5. Detection of potentially sensitive or risky content.
6. Human escalation when automated processing should not be trusted.
7. Ticket-based review workflow.
8. Role-based permissions.
9. Auditability of important operations.
10. System health monitoring.
11. Clear separation between application layers.
12. Extensible architecture for future enterprise integrations.

---

# 3. Core Features

## 3.1 Document Management

The application supports enterprise document ingestion.

Supported document types include:

- PDF
- DOCX
- TXT

Uploaded documents are validated before processing.

The document ingestion pipeline performs:

1. File validation.
2. File storage.
3. Text extraction.
4. Text normalization.
5. Chunking.
6. Metadata generation.
7. Embedding generation.
8. Vector indexing.
9. PostgreSQL metadata persistence.

The document service is responsible for this ingestion workflow.

Documents are stored with metadata including:

- Filename
- Document type
- File path
- File size
- Uploading user
- Processing status
- Checksum
- Chunk count
- Creation timestamp
- Update timestamp

Document processing states include:

- `processing`
- `indexed`
- `failed`

---

# 4. Knowledge Retrieval

The application uses semantic embeddings to represent document chunks.

The default embedding model used by the project is:

    sentence-transformers/all-MiniLM-L6-v2

The generated embeddings are stored in the project's FAISS vector index.

The vector store allows the system to find document sections that are semantically related to a user's query.

The retrieval workflow is:

    User Query
        |
        v
    Query Embedding
        |
        v
    FAISS Similarity Search
        |
        v
    Relevant Document Chunks
        |
        v
    AI / Compliance Processing

This allows the system to answer questions using enterprise documents instead of relying only on the general knowledge of an LLM.

---

# 5. AI / LLM Providers

The application supports configured LLM providers including:

- Google Gemini
- Groq

The application checks whether provider credentials are configured.

The health endpoint reports the configured providers without making unnecessary external LLM requests.

Example:

    {
        "status": "configured",
        "providers": [
            "gemini",
            "groq"
        ]
    }

API keys must be stored in environment variables.

Never commit API keys to GitHub.

Example:

    GEMINI_API_KEY=your_key_here
    GROQ_API_KEY=your_key_here

---

# 6. Compliance Workflow

The central purpose of the system is controlled compliance processing.

The system can identify situations that should not be handled automatically.

Examples include:

- PII detected
- High-risk clause
- Low confidence
- Unsupported claim
- Sensitive information

These compliance conditions can result in a human-review ticket.

Example:

    User Query
        |
        v
    Document Retrieval
        |
        v
    AI Analysis
        |
        v
    Compliance Verification
        |
        +--------------------+
        |                    |
        v                    v
      SAFE               RISK / UNCERTAIN
        |                    |
        v                    v
    Response              Ticket
                             |
                             v
                       Human Review

This is the main human-in-the-loop mechanism of the application.

---

# 7. User Roles

The application supports three main operational roles:

- Administrator
- Analyst
- Reviewer

The database explicitly restricts user roles to:

    admin
    analyst
    reviewer

The role is stored with the user account and is used by the authorization layer.

---

# 8. Administrator

The Administrator is responsible for system-level management.

Typical administrator responsibilities include:

- Managing users
- Managing user roles
- Managing application access
- Reviewing system activity
- Monitoring audit logs
- Monitoring application health
- Managing enterprise configuration
- Reviewing compliance activity
- Accessing administrative dashboards

The Administrator is not primarily responsible for performing every compliance analysis manually.

The Administrator is responsible for controlling the platform and ensuring that the workflow operates correctly.

Administrator access should therefore be restricted.

Administrative actions should be protected using role-based authorization.

---

# 9. Analyst

The Analyst is responsible for performing compliance analysis.

The Analyst's main job is:

    Analyze the assigned compliance task.

The Analyst can work with:

- Enterprise documents
- Retrieved document content
- Compliance flags
- AI-generated analysis
- Compliance tickets
- Relevant supporting information

The Analyst should focus on understanding the issue and determining whether the case is compliant, non-compliant, or requires further human review.

The Analyst should not automatically receive unrestricted administrative capabilities.

---

# 10. Reviewer

The Reviewer is responsible for human verification and final review of escalated compliance cases.

The Reviewer's main job is:

    Review the compliance case
    |
    v
    Validate the analysis
    |
    v
    Make the final human decision
    |
    v
    Resolve / Reject / Continue review

A Reviewer is therefore focused on the human-review stage rather than platform administration.

Reviewer permissions should be restricted to review-related operations.

---

# 11. Analyst vs Reviewer

Analyst and Reviewer are intentionally different roles.

## Analyst

Primary responsibility:

    ANALYSIS

The Analyst investigates the compliance issue.

Typical responsibilities:

- Read the query.
- Inspect relevant documents.
- Analyze compliance flags.
- Review AI output.
- Determine whether the information appears safe.
- Prepare analysis for review when necessary.
- Work on assigned compliance tasks.

---

## Reviewer

Primary responsibility:

    FINAL HUMAN REVIEW

The Reviewer validates the case after analysis.

Typical responsibilities:

- Inspect the analyst's work.
- Inspect evidence.
- Review compliance flags.
- Validate the proposed decision.
- Request additional review if required.
- Resolve the ticket.
- Reject the proposed result when necessary.
- Add resolution notes.

---

# 12. Important Workflow Rule

Analyst and Reviewer should NOT be treated as two completely unrelated systems.

They work on the SAME compliance case when the workflow requires it.

Example:

    Compliance Case #123
            |
            v
        Analyst
            |
            | Analysis
            v
        Reviewer
            |
            | Final verification
            v
        Resolution

The ticket represents the compliance case.

The Analyst works on the analysis stage.

The Reviewer works on the review/final verification stage.

This creates a controlled chain of responsibility.

---

# 13. Ticket Lifecycle

Compliance tickets represent cases requiring human attention.

Supported ticket states include:

    OPEN
    IN_REVIEW
    RESOLVED
    REJECTED
    CANCELLED
    CLOSED

Recommended workflow:

    OPEN
      |
      v
    IN_REVIEW
      |
      +----------------------+
      |                      |
      v                      v
    RESOLVED              REJECTED
      |
      v
    CLOSED

---

# 14. Ticket Creation

Tickets may be created when the compliance system detects a condition that requires human intervention.

Examples:

    PII_DETECTED
    HIGH_RISK_CLAUSE
    LOW_CONFIDENCE
    UNSUPPORTED_CLAIM
    SENSITIVE_INFORMATION

A ticket can contain information such as:

- Request ID
- Original query
- Compliance flags
- Confidence score
- Priority
- Source documents
- Description
- Assigned reviewer
- Current status
- Resolution notes
- Creation timestamp
- Update timestamp

---

# 15. Ticket Priority

Tickets can use the following priorities:

    LOW
    MEDIUM
    HIGH
    CRITICAL

Example compliance-to-priority mapping:

    PII_DETECTED
        -> CRITICAL

    HIGH_RISK_CLAUSE
        -> HIGH

    UNSUPPORTED_CLAIM
        -> HIGH

    SENSITIVE_INFORMATION
        -> HIGH

    LOW_CONFIDENCE
        -> MEDIUM

The exact priority may be overridden by authorized application logic where appropriate.

---

# 16. Ticket Assignment

A ticket can be assigned to a human reviewer.

Typical workflow:

    Ticket Created
          |
          v
    Ticket Assigned
          |
          v
    Reviewer Opens Ticket
          |
          v
    Review
          |
          v
    Resolution

When a ticket is assigned, it can move from:

    OPEN

to:

    IN_REVIEW

This makes the workflow visible on the dashboard.

---

# 17. Ticket Resolution

A reviewer can resolve a ticket after completing human verification.

A resolution should contain:

- Final status
- Resolution notes
- Reviewer information
- Resolution timestamp

Example:

    Status:
        RESOLVED

    Resolution:
        Human reviewer verified the retrieved
        document evidence and confirmed that
        the response is compliant.

Resolution information should remain associated with the ticket for auditability.

---

# 18. Document Upload Workflow

When a document is uploaded:

    1. User selects document.
    2. API receives file.
    3. File type is validated.
    4. File size is validated.
    5. File is stored.
    6. Document text is extracted.
    7. Text is divided into chunks.
    8. Embeddings are generated.
    9. Chunks are indexed in FAISS.
    10. Document metadata is stored in PostgreSQL.
    11. Document becomes searchable.

Supported extensions:

    .pdf
    .docx
    .txt

The document service defines a maximum file size of:

    20 MB

---

# 19. Document Status

A document can have one of the following states:

    processing

The document is currently being processed.

    indexed

The document has successfully completed processing and is available for retrieval.

    failed

The document processing pipeline failed.

The dashboard should use these states to communicate document availability.

---

# 20. Why PostgreSQL and FAISS Are Both Used

The application uses two different storage responsibilities.

## PostgreSQL

PostgreSQL stores structured application information.

Examples:

- Users
- Roles
- Documents
- Document metadata
- Tickets
- Audit logs
- Timestamps
- Relationships

---

## FAISS

FAISS is used for vector similarity search.

It stores/retrieves vector representations of document content.

The responsibilities are therefore:

    PostgreSQL
        =
    Structured application data

    FAISS
        =
    Semantic vector retrieval

They solve different problems and are not replacements for each other.

---

# 21. Authentication

The application uses authentication before protected operations are performed.

The authentication system is responsible for:

- User registration
- Password hashing
- Login
- JWT token creation
- User lookup
- Role validation
- Account status validation

Users authenticate and receive an access token.

The token is then used when accessing protected API endpoints.

---

# 22. Role-Based Access Control

Authorization is implemented through role-based permissions.

The authorization layer provides checks such as:

    require_admin()

    require_analyst_or_above()

    require_reviewer_or_admin()

It also supports permission-level checks.

Example:

    document:upload

The purpose is to ensure that users cannot access functionality outside their role.

---

# 23. Security Model

The application should follow the principle of least privilege.

A user should receive only the permissions required for their job.

Recommended model:

    ADMIN
      |
      +-- User management
      +-- System administration
      +-- Audit access
      +-- Platform monitoring

    ANALYST
      |
      +-- Compliance analysis
      +-- Document analysis
      +-- Ticket analysis
      +-- Assigned work

    REVIEWER
      |
      +-- Human review
      +-- Ticket review
      +-- Ticket resolution
      +-- Review notes

---

# 24. Audit Logging

Important application operations should be recorded in audit logs.

Audit logging provides traceability for enterprise compliance workflows.

Examples of events that may be audited:

- User login
- Document upload
- Document deletion
- Compliance analysis
- Ticket creation
- Ticket assignment
- Ticket status changes
- Ticket resolution
- Administrative operations

Audit information can be used by administrators to understand:

    WHO
      |
      v
    performed
      |
      v
    WHAT
      |
      v
    WHEN
      |
      v
    and potentially
      |
      v
    WHY / RESULT

---

# 25. Audit Dashboard

The dashboard provides audit-related information including:

- Audit summary
- Recent audit records
- Compliance flags
- Agent performance
- Time-based activity

Example API endpoints:

    GET /audit-log

    GET /audit-log/summary

    GET /audit-log/flags

    GET /audit-log/agents

These endpoints support the administrative monitoring workflow.

---

# 26. Health Monitoring

The application exposes health endpoints.

## Basic Health

    GET /health

Checks whether the application process is alive.

---

## Liveness

    GET /health/live

Used for container/orchestration-style liveness checks.

---

## Readiness

    GET /health/ready

Checks whether important dependencies required by the application are available.

The readiness response can include:

    database
    vector_store
    llm

Example:

    {
        "status": "ready",
        "service": "Enterprise Compliance Agent",
        "version": "1.0.0",
        "environment": "development",
        "checks": {
            "database": {
                "status": "healthy"
            },
            "vector_store": {
                "status": "healthy"
            },
            "llm": {
                "status": "configured"
            }
        }
    }

---

# 27. Database Health

The PostgreSQL database is checked using a lightweight:

    SELECT 1

query.

The health response reports:

- Database status
- Connection latency
- Error information when unavailable

A healthy database should report:

    "status": "healthy"

---

# 28. Vector Store Health

The application verifies that the configured FAISS index exists and is not empty.

The default index location is:

    data/indexes/documents.faiss

The health endpoint reports:

- Index status
- Index path
- Index size

---

# 29. LLM Health

The application verifies that at least one supported LLM provider is configured.

Supported providers include:

    Gemini
    Groq

The health check does not need to make an external model request just to verify configuration.

---

# 30. API Structure

The API is organized by responsibility.

Example structure:

    app/
    |
    +-- api/
    |   |
    |   +-- routes_auth.py
    |   +-- routes_documents.py
    |   +-- routes_tickets.py
    |   +-- routes_audit_log.py
    |   +-- routes_health.py
    |
    +-- auth/
    |   |
    |   +-- dependencies.py
    |   +-- password.py
    |   +-- jwt.py
    |   +-- rbac.py
    |
    +-- db/
    |   |
    |   +-- models.py
    |   +-- session.py
    |   +-- repositories/
    |
    +-- services/
    |   |
    |   +-- document_service.py
    |   +-- ticket_service.py
    |   +-- audit_service.py
    |
    +-- ingestion/
    |   |
    |   +-- loader.py
    |   +-- chunker.py
    |   +-- embeddings.py
    |   +-- index_manager.py
    |
    +-- schemas/
    |
    +-- config.py
    |
    +-- main.py

---

# 31. Layered Architecture

The application follows a layered architecture.

## API Layer

Responsible for:

- HTTP endpoints
- Request validation
- Authentication dependencies
- Response formatting
- HTTP error handling

Examples:

    routes_auth.py
    routes_documents.py
    routes_tickets.py
    routes_audit_log.py
    routes_health.py

---

## Service Layer

Responsible for business logic.

Examples:

    DocumentService
    TicketService
    AuditService

The service layer should not contain unnecessary HTTP-specific logic.

---

## Repository Layer

Responsible for database operations.

Examples:

    DocumentRepository
    TicketRepository
    UserRepository
    AuditRepository

Repositories communicate with PostgreSQL through SQLAlchemy.

---

## Database Layer

Responsible for:

- SQLAlchemy models
- Database sessions
- Relationships
- Constraints
- PostgreSQL persistence

---

# 32. User Data Model

Users contain information such as:

- ID
- Username
- Email
- Password hash
- Role
- Active status
- Created timestamp
- Updated timestamp

Allowed application roles are:

    admin
    analyst
    reviewer

---

# 33. Document Data Model

Documents contain:

- ID
- Filename
- Document type
- File path
- File size
- Uploaded by
- Status
- Checksum
- Chunk count
- Created timestamp
- Updated timestamp

Documents can have multiple document chunks.

---

# 34. Document Chunks

Each document can be divided into smaller chunks.

A chunk contains information such as:

- Chunk ID
- Document ID
- Chunk index
- Content
- Page number
- Source reference
- Metadata

The document-to-chunk relationship uses cascading deletion so that document chunks are removed when their parent document is deleted.

---

# 35. Ticket Data Model

Tickets represent compliance cases requiring human attention.

A ticket can contain:

- Ticket ID
- Request ID
- Ticket type
- Reason
- Priority
- Compliance flags
- Status
- Assigned reviewer
- Escalation email
- Resolution notes
- Creation timestamp
- Update timestamp

---

# 36. Ticket Repository

The TicketRepository provides database operations for tickets.

Typical operations include:

    create_ticket()

    get_by_id()

    get_by_request_id()

    get_all()

    get_by_status()

    get_by_priority()

    get_open_tickets()

    get_assigned_tickets()

    update_status()

    update_priority()

    assign_ticket()

    resolve_ticket()

    close_ticket()

    delete_ticket()

    get_summary()

---

# 37. Ticket Service

The TicketService contains business logic around compliance tickets.

Its responsibilities include:

- Creating tickets
- Validating ticket information
- Cleaning compliance flags
- Calculating or validating priority
- Managing ticket status
- Assigning tickets
- Resolving tickets
- Returning ticket statistics

The service layer is intentionally separated from the database repository.

---

# 38. Ticket API

Typical ticket operations include:

    GET /tickets

Retrieve tickets.

    GET /tickets/summary

Retrieve ticket statistics.

    POST /tickets

Create a compliance ticket.

Additional operations may include:

    GET /tickets/{ticket_id}

    PATCH /tickets/{ticket_id}

    POST /tickets/{ticket_id}/assign

    POST /tickets/{ticket_id}/resolve

The exact available endpoints should always match the currently deployed route implementation.

---

# 39. Ticket Creation Example

Example request:

    POST /tickets

Example body:

    {
        "request_id": "request-123",
        "query": "Can we share this customer information?",
        "compliance_flags": [
            "PII_DETECTED"
        ],
        "confidence_score": 0.72,
        "priority": "CRITICAL",
        "source_documents": [
            "privacy-policy.pdf"
        ],
        "description": "Customer information may contain PII."
    }

The API validates:

- Query
- Confidence score
- Priority
- Compliance flags
- Request structure

---

# 40. Ticket Dashboard

The ticket dashboard should allow authorized users to understand:

- Total tickets
- Open tickets
- Tickets in review
- Resolved tickets
- Critical tickets
- Ticket priority
- Compliance flags
- Assigned reviewer
- Ticket status

The dashboard is a human-review interface, not just a database listing.

---

# 41. Analyst Workflow

Recommended Analyst workflow:

    1. Login
          |
          v
    2. Open assigned compliance work
          |
          v
    3. Read user query
          |
          v
    4. Inspect retrieved documents
          |
          v
    5. Inspect compliance flags
          |
          v
    6. Analyze evidence
          |
          v
    7. Prepare analysis
          |
          v
    8. Escalate to Reviewer when required

The Analyst should focus on analysis and evidence.

---

# 42. Reviewer Workflow

Recommended Reviewer workflow:

    1. Login
          |
          v
    2. Open review queue
          |
          v
    3. Open assigned ticket
          |
          v
    4. Inspect original query
          |
          v
    5. Inspect analyst analysis
          |
          v
    6. Inspect source documents
          |
          v
    7. Validate compliance decision
          |
          +-----------------------+
          |                       |
          v                       v
      Approve                  Reject /
      / Resolve                Re-review
          |
          v
    Add resolution notes
          |
          v
    Resolve ticket

---

# 43. Administrator Workflow

Recommended Administrator workflow:

    1. Login
          |
          v
    2. Monitor dashboard
          |
          +---------------------+
          |                     |
          v                     v
      Users                 System Health
          |                     |
          v                     v
      Roles                  Database
                                |
                                v
                           Vector Store
                                |
                                v
                              LLM
          |
          v
      Audit Logs
          |
          v
      Compliance Monitoring

---

# 44. Security Principles

The application should follow these principles:

## Authentication

Every protected operation must require an authenticated user.

## Authorization

Authentication alone is not sufficient.

The user's role must also be checked.

## Least Privilege

Users should receive only the permissions required for their role.

## Password Security

Passwords must never be stored as plain text.

Only password hashes should be stored.

## Token Security

JWT tokens must be protected and should not be committed to source control.

## Secret Management

API keys and database credentials must be provided through environment variables.

---

# 45. Environment Configuration

Create a local `.env` file.

Example:

    APP_NAME=Enterprise Compliance Agent
    APP_VERSION=1.0.0
    ENVIRONMENT=development

    DATABASE_URL=postgresql://USER:PASSWORD@HOST:PORT/DATABASE

    GEMINI_API_KEY=your_gemini_key
    GROQ_API_KEY=your_groq_key

    FAISS_INDEX_PATH=data/indexes/documents.faiss

    UPLOAD_DIR=data/documents

Do not commit `.env`.

Add it to `.gitignore`.

---

# 46. Installation

Clone the repository.

Create a virtual environment.

Windows:

    python -m venv .venv

Activate:

    .venv\Scripts\activate

Install dependencies:

    pip install -r requirements.txt

---

# 47. Environment Setup

Create:

    .env

Configure:

    DATABASE_URL

    GEMINI_API_KEY

    GROQ_API_KEY

    FAISS_INDEX_PATH

    UPLOAD_DIR

Make sure PostgreSQL is reachable before starting the application.

---

# 48. Run the Application

Start the FastAPI server:

    uvicorn app.main:app --reload

The development API is available at:

    http://127.0.0.1:8000

Swagger documentation:

    http://127.0.0.1:8000/docs

OpenAPI JSON:

    http://127.0.0.1:8000/openapi.json

---

# 49. Basic Verification

After starting the server, verify:

    GET /health

Expected:

    200 OK

Then:

    GET /health/live

Expected:

    200 OK

Then:

    GET /health/ready

Expected:

    200 OK

when all required dependencies are healthy.

---

# 50. Readiness Troubleshooting

If:

    GET /health/ready

returns:

    503 Service Unavailable

check the response body.

Example:

    {
        "status": "not_ready",
        "checks": {
            "database": {
                "status": "unhealthy"
            },
            "vector_store": {
                "status": "healthy"
            }
        }
    }

If database is unhealthy:

- Check DATABASE_URL.
- Check PostgreSQL availability.
- Check database credentials.
- Check network connectivity.

If vector store is unhealthy:

- Check FAISS_INDEX_PATH.
- Check that the FAISS index exists.
- Check that the file is not empty.

---

# 51. Document Testing

Test document upload using:

    POST /documents

Upload a supported:

    PDF
    DOCX
    TXT

After successful processing:

    GET /documents

should show the uploaded document.

Document statistics can also be used by the dashboard where supported by the API.

---

# 52. Ticket Testing

Test:

    GET /tickets

Then:

    GET /tickets/summary

Then create a ticket:

    POST /tickets

Verify that the ticket appears in:

    GET /tickets

Then test assignment and review workflow.

---

# 53. Audit Testing

Verify:

    GET /audit-log

Then:

    GET /audit-log/summary

Then:

    GET /audit-log/flags

Then:

    GET /audit-log/agents

The dashboard should use these endpoints to display compliance activity.

---

# 54. Recommended End-to-End Demo

For a reviewer demonstration, use this sequence.

## Step 1 - Login

Login as an authorized enterprise user.

Show that the application identifies the user's role.

---

## Step 2 - Upload Document

Upload a sample enterprise compliance PDF.

Show:

    Filename
    Document status
    Processing
    Indexed

---

## Step 3 - Query / Analyze

Ask a question related to the uploaded document.

The system retrieves relevant document information.

---

## Step 4 - Compliance Detection

Show a case where the compliance system identifies a risk.

For example:

    PII_DETECTED

or:

    HIGH_RISK_CLAUSE

---

## Step 5 - Ticket Creation

Show that a compliance ticket is created.

The ticket should contain:

    Query
    Compliance Flag
    Confidence
    Priority
    Source Document
    Status

---

## Step 6 - Analyst

Login as Analyst.

Show the same compliance case.

The Analyst reviews:

    Query
    Evidence
    Source Documents
    Compliance Flags

The Analyst performs the analysis.

---

## Step 7 - Reviewer

Login as Reviewer.

Show the same ticket/case.

The Reviewer verifies the Analyst's work.

The Reviewer makes the final human decision.

---

## Step 8 - Resolve

Resolve the ticket.

Add resolution notes.

Example:

    "Reviewed the source policy and confirmed
     that the proposed response complies with
     the applicable policy."

---

## Step 9 - Audit Log

Open:

    /audit-log

Show that the workflow has been recorded.

This demonstrates traceability.

---

## Step 10 - Health

Open:

    /health/ready

Show:

    Database: healthy
    Vector Store: healthy
    LLM: configured

This demonstrates that the platform dependencies are operational.

---

# 55. Example End-to-End Workflow

The complete business flow is:

    ADMIN
      |
      | Manages platform
      |
      v
    DOCUMENT UPLOAD
      |
      v
    DOCUMENT PROCESSING
      |
      v
    TEXT EXTRACTION
      |
      v
    CHUNKING
      |
      v
    EMBEDDINGS
      |
      v
    FAISS INDEX
      |
      v
    USER QUERY
      |
      v
    RETRIEVAL
      |
      v
    AI ANALYSIS
      |
      v
    COMPLIANCE VERIFICATION
      |
      +----------------------------+
      |                            |
      | SAFE                       | RISK / UNCERTAIN
      v                            v
    RESPONSE                    TICKET
                                   |
                                   v
                                ANALYST
                                   |
                                   v
                                REVIEWER
                                   |
                                   v
                              RESOLUTION
                                   |
                                   v
                               AUDIT LOG

---

# 56. Why Human Review Exists

AI systems can produce incorrect, unsupported, or unsafe outputs.

Therefore, the application should not automatically return every AI-generated result.

When the system identifies:

- Sensitive information
- PII
- High-risk clauses
- Low confidence
- Unsupported claims

the case can be escalated.

The human-review workflow provides an additional control layer.

This creates:

    AI
      +
    Retrieval
      +
    Compliance Verification
      +
    Human Review
      =
    Controlled Enterprise Workflow

---

# 57. Error Handling

The application should return appropriate HTTP status codes.

Common responses:

    200 OK

Successful request.

    201 Created

Resource successfully created.

    400 Bad Request

Invalid request.

    401 Unauthorized

Authentication required or invalid.

    403 Forbidden

Authenticated user does not have sufficient permissions.

    404 Not Found

Requested resource does not exist.

    422 Unprocessable Entity

Request body or query parameters failed validation.

    500 Internal Server Error

Unexpected server-side failure.

    503 Service Unavailable

Required service/dependency is unavailable.

---

# 58. Understanding HTTP 422

A `422` response normally means that the request reached FastAPI but the request data did not satisfy the API schema.

For example:

    POST /tickets

may fail if:

- Required query is missing.
- Query is empty.
- Confidence is outside 0-1.
- Priority is invalid.
- Request body has incorrect field names.
- Data type does not match the schema.

When debugging a 422 response, inspect the JSON response returned by FastAPI.

Do not rely only on:

    Error: [object Object]

The frontend should ideally display the actual validation details returned by the API.

---

# 59. Logging

The application uses structured request logging.

Logs include information such as:

    HTTP method
    Endpoint
    Status code
    Request ID
    Latency

Example:

    GET /tickets
    status=200
    request_id=...
    latency_ms=...

This helps identify failures in production and development.

---

# 60. Request IDs

Requests can be associated with a unique request ID.

This helps correlate:

    Frontend request
          |
          v
    API request
          |
          v
    Service operation
          |
          v
    Database operation
          |
          v
    Error log

Request IDs are especially useful when investigating production failures.

---

# 61. Database Architecture

SQLAlchemy is used for database interaction.

The application uses a session factory.

The database layer contains:

    engine
    SessionLocal
    get_db()

The application uses PostgreSQL as the primary relational database.

---

# 62. Database Relationships

Important relationships include:

    User
      |
      +---- Documents uploaded by user
      |
      +---- Tickets assigned to user
      |
      +---- Audit logs generated by user

Documents:

    Document
       |
       +---- DocumentChunk
       |
       +---- DocumentChunk
       |
       +---- DocumentChunk

Tickets:

    Ticket
       |
       +---- Assigned User
       |
       +---- Request
       |
       +---- Compliance information

---

# 63. Data Integrity

The database uses constraints and relationships to protect data.

Examples include:

- Unique usernames
- Unique email addresses
- Valid user roles
- Valid document status
- Foreign-key relationships
- Cascading document chunk deletion

The User model explicitly limits roles to:

    admin
    analyst
    reviewer

---

# 64. Performance Considerations

Potential performance-sensitive operations include:

- Embedding generation
- FAISS indexing
- Large document processing
- PostgreSQL queries
- LLM requests

For this reason:

- Documents should be processed in controlled chunks.
- Database connections should be managed correctly.
- Expensive model initialization should not happen unnecessarily for every request.
- Vector indexes should be reused rather than rebuilt for every query.
- Pagination should be used for dashboard lists.

---

# 65. Pagination

Large dashboard datasets should not be returned in a single response.

Example:

    GET /tickets?page=1&page_size=20

The application supports pagination to limit the amount of data returned per request.

This is important for:

- Tickets
- Documents
- Audit logs
- Other large enterprise datasets

---

# 66. Frontend Dashboards

The project includes dashboard pages for operational workflows.

Examples include:

    dashboard.html

    tickets.html

These pages consume backend APIs.

The frontend should not directly access PostgreSQL or FAISS.

The correct architecture is:

    Frontend
       |
       v
    FastAPI API
       |
       v
    Service Layer
       |
       v
    Repository / AI Layer
       |
       v
    PostgreSQL / FAISS / LLM

---

# 67. Dashboard Responsibilities

The main dashboard can provide:

- System health
- Compliance summary
- Audit activity
- Agent performance
- Compliance flags
- Recent audit events

The ticket dashboard can provide:

- Ticket list
- Ticket summary
- Ticket priority
- Ticket status
- Compliance flags
- Assignment
- Review
- Resolution

---

# 68. Security Expectations for Frontend

The frontend must not:

- Store database passwords.
- Store LLM API keys.
- Directly access PostgreSQL.
- Directly modify FAISS files.
- Bypass API authorization.

All protected operations should go through the backend API.

---

# 69. Production Considerations

Before production deployment:

- Disable development-only settings.
- Configure production database credentials.
- Use HTTPS.
- Store secrets securely.
- Configure secure JWT settings.
- Restrict administrative access.
- Configure logging.
- Configure monitoring.
- Configure backups.
- Protect uploaded documents.
- Protect FAISS indexes.
- Validate file uploads.
- Configure appropriate CORS.
- Use a production ASGI server configuration.

---

# 70. Recommended Role Separation

The recommended business separation is:

| Role | Main Responsibility |
|------|---------------------|
| Admin | Platform and user administration |
| Analyst | Compliance analysis |
| Reviewer | Final human review and resolution |

The important distinction is:

    Analyst = ANALYZE

    Reviewer = VERIFY / DECIDE

    Admin = MANAGE PLATFORM

The Analyst and Reviewer may work on the same compliance case, but they perform different stages of the workflow.

---

# 71. Compliance Case Example

Example:

A user asks:

    "Can we send this customer information
     to an external partner?"

The system retrieves relevant company policy.

The AI analyzes the policy.

The compliance verifier identifies:

    PII_DETECTED

The system creates:

    Ticket #1042

Priority:

    CRITICAL

Status:

    OPEN

The Analyst opens Ticket #1042.

The Analyst reviews the evidence and prepares an analysis.

The ticket moves to:

    IN_REVIEW

The Reviewer opens the same Ticket #1042.

The Reviewer verifies the evidence.

The Reviewer adds:

    "Customer information contains PII.
     External sharing requires the approved
     privacy process."

The Reviewer resolves the ticket.

Final status:

    RESOLVED

The action is recorded in the audit system.

---

# 72. Important Design Principle

The system should maintain a complete chain of evidence.

For a compliance decision, the reviewer should be able to understand:

    What did the user ask?

    Which documents were retrieved?

    What compliance issue was detected?

    What did the Analyst determine?

    Who performed the final review?

    What decision was made?

    When was the decision made?

    What resolution note was recorded?

This is critical for enterprise compliance and auditability.

---

# 73. Troubleshooting

## Server does not start

Run:

    uvicorn app.main:app --reload

Check the traceback.

Do not rely only on the last frontend error.

The backend traceback is the actual source of the problem.

---

## 500 Internal Server Error

Check the FastAPI terminal.

A browser message such as:

    Unable to retrieve tickets

is only a frontend message.

The actual reason will normally appear in the backend logs.

---

## 422 Unprocessable Entity

Check the response body.

The request schema does not match the API schema.

Verify:

- Field names
- Required fields
- Data types
- Allowed values

---

## 503 Service Unavailable

Check:

    GET /health/ready

Inspect:

    database
    vector_store
    llm

The unhealthy dependency identifies what needs attention.

---

# 74. Development Checklist

Before considering the application ready:

- [ ] Server starts successfully.
- [ ] `/health` works.
- [ ] `/health/live` works.
- [ ] `/health/ready` reports expected dependencies.
- [ ] Login works.
- [ ] JWT authentication works.
- [ ] Role authorization works.
- [ ] Admin access is protected.
- [ ] Analyst access is protected.
- [ ] Reviewer access is protected.
- [ ] Document upload works.
- [ ] PDF processing works.
- [ ] Document indexing works.
- [ ] Document retrieval works.
- [ ] Ticket creation works.
- [ ] Ticket listing works.
- [ ] Ticket assignment works.
- [ ] Ticket review works.
- [ ] Ticket resolution works.
- [ ] Audit logs are generated.
- [ ] Dashboard loads without API errors.
- [ ] Secrets are not committed.
- [ ] `.env` is ignored by Git.

---

# 75. Git Security

Never commit:

    .env

    API keys

    Database passwords

    JWT secrets

    Private credentials

    Large generated vector files unless intentionally required

Use:

    .gitignore

to protect secrets and local/generated files.

---

# 76. Project Architecture Summary

The complete system can be understood as:

    ┌───────────────────────────────┐
    │          Frontend             │
    │                               │
    │ dashboard.html                │
    │ tickets.html                  │
    └───────────────┬───────────────┘
                    |
                    v
    ┌───────────────────────────────┐
    │          FastAPI              │
    │                               │
    │ Authentication                │
    │ Documents                     │
    │ Tickets                       │
    │ Audit Logs                    │
    │ Health                        │
    └───────────────┬───────────────┘
                    |
                    v
    ┌───────────────────────────────┐
    │        Service Layer          │
    │                               │
    │ DocumentService               │
    │ TicketService                 │
    │ AuditService                  │
    └───────────────┬───────────────┘
                    |
          ┌─────────┴─────────┐
          |                   |
          v                   v
    ┌───────────────┐   ┌───────────────┐
    │ PostgreSQL    │   │     FAISS     │
    │               │   │               │
    │ Users         │   │ Embeddings    │
    │ Documents     │   │ Vector Search │
    │ Tickets       │   │               │
    │ Audit Logs    │   │               │
    └───────────────┘   └───────────────┘
                             
                    +
                             
                    ┌───────────────┐
                    │ LLM Providers │
                    │               │
                    │ Gemini        │
                    │ Groq          │
                    └───────────────┘

---

# 77. Final Business Workflow

The Enterprise Compliance Agent provides the following controlled workflow:

    DOCUMENT
       |
       v
    INGEST
       |
       v
    INDEX
       |
       v
    RETRIEVE
       |
       v
    ANALYZE
       |
       v
    VERIFY COMPLIANCE
       |
       +-----------------------------+
       |                             |
       v                             v
    SAFE                         RISK / UNCERTAIN
       |                             |
       v                             v
    RESPONSE                      TICKET
                                     |
                                     v
                                  ANALYST
                                     |
                                     v
                                  REVIEWER
                                     |
                                     v
                                  RESOLVE
                                     |
                                     v
                                 AUDIT LOG

This workflow combines AI automation with human oversight.

---

# 78. Conclusion

The Enterprise Compliance Agent is an enterprise-oriented AI compliance platform that combines document intelligence, semantic retrieval, AI analysis, compliance verification, role-based access control, human review, ticket management, audit logging, and system monitoring.

The architecture separates:

    API
    |
    Service
    |
    Repository
    |
    Database / Vector Store / LLM

The role model separates:

    ADMIN
       |
       | Platform management
       v

    ANALYST
       |
       | Compliance analysis
       v

    REVIEWER
       |
       | Human verification
       v

    RESOLUTION

This separation provides a controlled, traceable, and extensible workflow suitable for enterprise compliance use cases.