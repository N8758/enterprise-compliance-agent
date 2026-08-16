# Enterprise Compliance Agent — API Documentation

## 1. Overview

The Enterprise Compliance Agent exposes a REST API built with **FastAPI**.

The API provides functionality for:

- Authentication
- User registration and login
- Document ingestion and management
- Enterprise document querying
- RAG-based retrieval
- Compliance verification
- Human-review escalation
- Compliance ticket management
- Audit logging
- Governance dashboard metrics
- Application health monitoring

---

# 2. Base URL

### Local development

```text
http://localhost:8000
```

or:

```text
http://127.0.0.1:8000
```

### API documentation

FastAPI automatically provides:

```text
http://localhost:8000/docs
```

Swagger UI:

```text
http://localhost:8000/docs
```

OpenAPI schema:

```text
http://localhost:8000/openapi.json
```

ReDoc:

```text
http://localhost:8000/redoc
```

---

# 3. Authentication

Protected endpoints use JWT authentication.

The client should send the access token using:

```http
Authorization: Bearer <ACCESS_TOKEN>
```

Example:

```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

The token is generated after successful authentication.

---

# 4. Authentication API

## 4.1 Register

### Endpoint

```http
POST /auth/register
```

### Description

Creates a new application user.

### Request

```json
{
  "email": "user@example.com",
  "password": "StrongPassword123",
  "full_name": "Enterprise User",
  "role": "ANALYST"
}
```

### Example response

```json
{
  "message": "User registered successfully",
  "user": {
    "email": "user@example.com",
    "full_name": "Enterprise User",
    "role": "ANALYST"
  }
}
```

---

## 4.2 Login

### Endpoint

```http
POST /auth/login
```

### Description

Authenticates a user and returns a JWT access token.

### Request

```json
{
  "email": "user@example.com",
  "password": "StrongPassword123"
}
```

### Example response

```json
{
  "access_token": "JWT_ACCESS_TOKEN",
  "token_type": "bearer"
}
```

### Using the token

Send the returned token with protected requests:

```http
Authorization: Bearer JWT_ACCESS_TOKEN
```

---

# 5. User Roles

The application supports role-based access.

## ANALYST

The analyst is responsible for:

- Uploading and reviewing enterprise documents
- Running document queries
- Viewing AI-generated responses
- Reviewing compliance analysis
- Creating compliance tickets
- Monitoring governance information
- Performing first-level analysis

The analyst should not perform final human-review decisions when the workflow requires an independent reviewer.

---

## REVIEWER

The reviewer is responsible for:

- Reviewing escalated compliance tickets
- Inspecting flagged requests
- Reviewing supporting documents
- Evaluating AI compliance decisions
- Assigning/reviewing tickets
- Adding resolution notes
- Resolving or rejecting tickets

The reviewer performs the human decision step.

---

## ADMIN

The administrator is responsible for:

- Managing users
- Managing application configuration
- Monitoring system health
- Managing governance configuration
- Reviewing application-wide activity
- Managing administrative operations

Administrative operations should be protected with the appropriate role.

---

# 6. Documents API

The document API manages enterprise documents used by the RAG pipeline.

## 6.1 List Documents

### Endpoint

```http
GET /documents
```

### Description

Returns indexed enterprise documents.

### Example

```http
GET /documents?page=1&page_size=20
```

### Example response

```json
{
  "items": [],
  "page": 1,
  "page_size": 20,
  "total": 0
}
```

---

## 6.2 Upload Document

### Endpoint

```http
POST /documents
```

### Content type

```http
multipart/form-data
```

### Example

```text
file = company_policy.pdf
```

### Description

Uploads a document for processing and indexing.

The ingestion pipeline can perform:

1. File validation
2. PDF/text extraction
3. Text normalization
4. Chunking
5. Embedding generation
6. FAISS indexing
7. Metadata storage

---

## 6.3 Get Document

### Endpoint

```http
GET /documents/{document_id}
```

### Description

Returns information about a specific document.

### Example

```http
GET /documents/123
```

---

## 6.4 Delete Document

### Endpoint

```http
DELETE /documents/{document_id}
```

### Description

Deletes a document and its associated metadata/index information where supported.

---

# 7. Query API

The query API is used to ask questions against enterprise documents.

## 7.1 Query Enterprise Documents

### Endpoint

```http
POST /query
```

### Description

Processes an enterprise question through the RAG pipeline.

Typical pipeline:

```text
User Query
    |
    v
Query Processing
    |
    v
Embedding
    |
    v
FAISS Retrieval
    |
    v
Relevant Chunks
    |
    v
LLM Generation
    |
    v
Compliance Verification
    |
    v
Final Response / Escalation
```

### Example request

```json
{
  "query": "What is the company's data retention policy?"
}
```

### Example successful response

```json
{
  "request_id": "request-id",
  "answer": "The company retains customer records according to the applicable retention policy.",
  "confidence_score": 0.91,
  "compliance_flags": [],
  "escalation_required": false
}
```

---

# 8. Compliance Verification

The Compliance Verifier evaluates generated responses before they are returned.

Potential compliance flags include:

```text
PII_DETECTED
HIGH_RISK_CLAUSE
LOW_CONFIDENCE
UNSUPPORTED_CLAIM
SENSITIVE_INFORMATION
```

Example:

```json
{
  "confidence_score": 0.42,
  "compliance_flags": [
    "LOW_CONFIDENCE"
  ],
  "escalation_required": true
}
```

When escalation is required, the system can create a human-review ticket.

---

# 9. Tickets API

The ticket API manages compliance-review tickets.

## 9.1 List Tickets

### Endpoint

```http
GET /tickets
```

### Query parameters

```text
page
page_size
status
priority
assigned_to
compliance_flag
```

### Example

```http
GET /tickets?page=1&page_size=20
```

### Example response

```json
{
  "items": [],
  "page": 1,
  "page_size": 20,
  "total": 0
}
```

---

## 9.2 Create Ticket

### Endpoint

```http
POST /tickets
```

### Description

Creates a compliance or human-review ticket.

### Example request

```json
{
  "request_id": "request-123",
  "query": "Explain the sensitive customer information policy.",
  "compliance_flags": [
    "SENSITIVE_INFORMATION"
  ],
  "confidence_score": 0.48,
  "priority": "HIGH",
  "source_documents": [
    "company-policy.pdf"
  ],
  "description": "Manual compliance review required."
}
```

### Example response

```json
{
  "ticket_id": "ticket-123",
  "request_id": "request-123",
  "title": "Compliance Review Required",
  "description": "Manual compliance review required.",
  "compliance_flags": [
    "SENSITIVE_INFORMATION"
  ],
  "confidence_score": 0.48,
  "priority": "HIGH",
  "status": "OPEN",
  "assigned_to": null,
  "resolution_note": null
}
```

---

# 10. Ticket Status

Supported ticket statuses:

```text
OPEN
IN_REVIEW
RESOLVED
REJECTED
CANCELLED
```

### Workflow

```text
OPEN
  |
  v
IN_REVIEW
  |
  +---------> RESOLVED
  |
  +---------> REJECTED
  |
  +---------> CANCELLED
```

---

# 11. Ticket Priority

Supported priorities:

```text
LOW
MEDIUM
HIGH
CRITICAL
```

Recommended interpretation:

| Priority | Meaning |
|---|---|
| LOW | Minor compliance concern |
| MEDIUM | Normal review required |
| HIGH | Significant compliance concern |
| CRITICAL | Immediate human intervention required |

---

# 12. Get Ticket

### Endpoint

```http
GET /tickets/{ticket_id}
```

### Description

Returns a specific compliance ticket.

---

# 13. Update Ticket Status

### Endpoint

```http
PATCH /tickets/{ticket_id}/status
```

### Example request

```json
{
  "status": "RESOLVED",
  "resolution_note": "Reviewed the source document and verified the response."
}
```

---

# 14. Assign Ticket

### Endpoint

```http
PATCH /tickets/{ticket_id}/assign
```

### Example request

```json
{
  "assigned_to": "reviewer@example.com"
}
```

### Description

Assigns an escalated ticket to a human reviewer.

---

# 15. Resolve Ticket

### Endpoint

```http
POST /tickets/{ticket_id}/resolve
```

### Example request

```json
{
  "resolution_note": "Reviewed evidence and approved the response."
}
```

### Example response

```json
{
  "success": true,
  "ticket_id": "ticket-123",
  "status": "RESOLVED"
}
```

---

# 16. Ticket Summary

### Endpoint

```http
GET /tickets/summary
```

### Description

Returns ticket statistics used by the governance dashboard.

### Example response

```json
{
  "total_tickets": 10,
  "open_tickets": 4,
  "in_review_tickets": 2,
  "resolved_tickets": 3,
  "rejected_tickets": 1,
  "critical_tickets": 1,
  "status_counts": {
    "OPEN": 4,
    "IN_REVIEW": 2,
    "RESOLVED": 3,
    "REJECTED": 1
  },
  "priority_counts": {
    "LOW": 1,
    "MEDIUM": 5,
    "HIGH": 3,
    "CRITICAL": 1
  },
  "flags": {
    "LOW_CONFIDENCE": 3,
    "PII_DETECTED": 2
  }
}
```

---

# 17. Audit Log API

The audit system records important AI and governance events.

Audit records can include:

- User queries
- AI decisions
- Compliance flags
- Human escalations
- Model information
- Latency
- Confidence
- Token usage
- Estimated cost
- Reviewer actions

---

# 18. List Audit Logs

### Endpoint

```http
GET /audit-log
```

### Example

```http
GET /audit-log?page=1&page_size=8
```

### Example response

```json
{
  "items": [],
  "page": 1,
  "page_size": 8,
  "total": 0
}
```

---

# 19. Audit Summary

### Endpoint

```http
GET /audit-log/summary
```

### Query parameter

```text
days
```

### Example

```http
GET /audit-log/summary?days=7
```

### Description

Returns governance metrics for the requested time period.

---

# 20. Audit Flags

### Endpoint

```http
GET /audit-log/flags
```

### Example

```http
GET /audit-log/flags?days=7
```

### Description

Returns compliance-flag statistics.

Example:

```json
{
  "flags": {
    "PII_DETECTED": 4,
    "LOW_CONFIDENCE": 7,
    "HIGH_RISK_CLAUSE": 2
  }
}
```

---

# 21. Audit Agent Performance

### Endpoint

```http
GET /audit-log/agents
```

### Example

```http
GET /audit-log/agents?days=7
```

### Description

Returns AI-agent performance information.

Typical metrics include:

- Request count
- Average latency
- Average confidence
- Model usage
- Success/failure counts
- Escalation counts
- Estimated cost

---

# 22. Health API

The health API provides application and dependency health information.

---

## 22.1 Basic Health

### Endpoint

```http
GET /health
```

### Example response

```json
{
  "status": "healthy",
  "service": "Enterprise Compliance Agent",
  "version": "1.0.0",
  "environment": "development",
  "timestamp": "2026-08-16T00:00:00+00:00"
}
```

---

## 22.2 Liveness

### Endpoint

```http
GET /health/live
```

### Description

Checks whether the application process is running.

### Example response

```json
{
  "status": "alive",
  "service": "Enterprise Compliance Agent",
  "timestamp": "2026-08-16T00:00:00+00:00"
}
```

---

## 22.3 Readiness

### Endpoint

```http
GET /health/ready
```

### Description

Checks whether the application is ready to serve requests.

The readiness check can verify:

- PostgreSQL
- FAISS vector store
- LLM configuration

### Healthy response

```json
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
```

### Unhealthy response

The API returns:

```http
503 Service Unavailable
```

when a required dependency is unavailable.

Example:

```json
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
```

---

# 23. HTTP Status Codes

The API uses standard HTTP status codes.

| Status | Meaning |
|---|---|
| 200 | Request successful |
| 201 | Resource created |
| 204 | Successful request with no response body |
| 400 | Invalid request |
| 401 | Authentication required/invalid |
| 403 | Insufficient permissions |
| 404 | Resource not found |
| 409 | Resource conflict |
| 422 | Request validation failed |
| 500 | Internal server error |
| 503 | Service/dependency unavailable |

---

# 24. Validation Errors

FastAPI returns HTTP `422` when a request does not match the expected schema.

Example:

```json
{
  "detail": [
    {
      "type": "missing",
      "loc": [
        "body",
        "query"
      ],
      "msg": "Field required"
    }
  ]
}
```

The frontend should display the validation message instead of only displaying:

```text
[object Object]
```

---

# 25. Error Response Format

Application errors should return a JSON response.

Example:

```json
{
  "detail": "Unable to retrieve compliance tickets."
}
```

Validation errors may contain multiple error objects.

Example:

```json
{
  "detail": [
    {
      "type": "string_too_short",
      "loc": [
        "body",
        "query"
      ],
      "msg": "String should have at least 1 character"
    }
  ]
}
```

---

# 26. Pagination

List APIs use pagination.

Example:

```http
GET /tickets?page=1&page_size=20
```

Parameters:

```text
page
page_size
```

Recommended limits:

```text
page >= 1
1 <= page_size <= 100
```

Example:

```json
{
  "items": [],
  "page": 1,
  "page_size": 20,
  "total": 0
}
```

---

# 27. RAG Architecture

The application uses a retrieval-augmented generation architecture.

```text
                    +----------------+
                    |     User       |
                    +-------+--------+
                            |
                            v
                    +----------------+
                    |   FastAPI API  |
                    +-------+--------+
                            |
                            v
                    +----------------+
                    | Query Service  |
                    +-------+--------+
                            |
                            v
                    +----------------+
                    |   Embeddings   |
                    +-------+--------+
                            |
                            v
                    +----------------+
                    | FAISS Vector   |
                    |     Store      |
                    +-------+--------+
                            |
                            v
                    +----------------+
                    | Relevant       |
                    | Documents      |
                    +-------+--------+
                            |
                            v
                    +----------------+
                    | LLM Generation |
                    +-------+--------+
                            |
                            v
                    +----------------+
                    | Compliance     |
                    | Verification   |
                    +-------+--------+
                       /         \
                      /           \
                     v             v
               Safe Response    Escalation
                                   |
                                   v
                              Human Ticket
                                   |
                                   v
                                Reviewer
```

---

# 28. Compliance Workflow

A typical request follows this workflow:

```text
1. User submits query
        |
        v
2. Query is received by API
        |
        v
3. Relevant enterprise documents are retrieved
        |
        v
4. LLM generates response
        |
        v
5. Compliance verifier evaluates response
        |
        +-----------------------+
        |                       |
        v                       v
   Safe response          Compliance issue
        |                       |
        v                       v
     User                  Ticket created
                                |
                                v
                           Human reviewer
                                |
                       +--------+--------+
                       |                 |
                       v                 v
                    Resolve           Reject
```

---

# 29. Human Review Workflow

Human review exists to prevent risky AI responses from being returned automatically.

Example:

```text
AI Response
     |
     v
Compliance Verification
     |
     v
Risk detected
     |
     v
Ticket OPEN
     |
     v
Reviewer assignment
     |
     v
Ticket IN_REVIEW
     |
     v
Reviewer examines:
    - Original query
    - AI response
    - Compliance flags
    - Confidence
    - Source documents
     |
     +------------------+
     |                  |
     v                  v
  APPROVE             REJECT
     |                  |
     v                  v
RESOLVED             REJECTED
```

---

# 30. Analyst vs Reviewer Responsibilities

## Analyst

The analyst performs analysis and operational work.

Typical responsibilities:

```text
Documents
    |
    +-- Upload
    +-- Inspect
    +-- Query
    +-- Analyze
    +-- Identify compliance concerns
    +-- Create/escalate tickets
```

The analyst does not replace the independent reviewer decision.

---

## Reviewer

The reviewer handles the human compliance decision.

Typical responsibilities:

```text
Compliance Ticket
       |
       v
Review evidence
       |
       v
Review source documents
       |
       v
Review AI response
       |
       v
Review compliance flags
       |
       v
Make decision
       |
       +---------> RESOLVED
       |
       +---------> REJECTED
```

---

# 31. Security

Sensitive configuration must never be committed to source control.

The following values must remain private:

```text
GEMINI_API_KEY
GROQ_API_KEY
DATABASE_URL
JWT_SECRET_KEY
```

Use environment variables.

Example:

```env
GEMINI_API_KEY=your-key
GROQ_API_KEY=your-key
DATABASE_URL=your-database-url
JWT_SECRET_KEY=your-secret
```

Never place real secrets inside:

```text
README.md
docs/
frontend/
GitHub
Dockerfile
docker-compose.yml
```

Use `.env` locally and `.env.example` for documentation.

---

# 32. CORS

During local development, the frontend may run separately from the FastAPI backend.

Example:

```text
Frontend:
http://127.0.0.1:5500

Backend:
http://localhost:8000
```

The backend must allow the configured frontend origin.

For production, use an explicit allow-list rather than allowing arbitrary origins.

---

# 33. Database

The application uses PostgreSQL through SQLAlchemy.

Main database responsibilities include:

```text
Users
Documents
Queries
Tickets
Audit Logs
Governance Records
```

The application creates database sessions using the configured database URL.

---

# 34. Vector Store

FAISS is used for document retrieval.

Default index:

```text
data/indexes/documents.faiss
```

Metadata:

```text
data/indexes/metadata.json
```

The health endpoint verifies that the FAISS index exists and is not empty.

---

# 35. LLM Providers

The application supports:

### Primary provider

```text
Gemini
```

### Fallback provider

```text
Groq
```

Configuration is controlled using environment variables.

Example:

```env
PRIMARY_LLM=gemini
FALLBACK_LLM=groq
```

---

# 36. Configuration

Important configuration values include:

```env
APP_NAME
APP_ENV
DEBUG

PRIMARY_LLM
FALLBACK_LLM

GEMINI_API_KEY
GEMINI_MODEL

GROQ_API_KEY
GROQ_MODEL

DATABASE_URL

JWT_SECRET_KEY
JWT_ALGORITHM
ACCESS_TOKEN_EXPIRE_MINUTES

EMBEDDING_MODEL
TOP_K
SIMILARITY_THRESHOLD

CONFIDENCE_THRESHOLD

FAISS_INDEX_PATH
FAISS_METADATA_PATH
```

---

# 37. API Testing

The API can be tested using:

```text
Swagger UI
Postman
curl
Frontend application
Automated pytest tests
```

Swagger:

```text
http://localhost:8000/docs
```

---

# 38. Example curl Requests

## Health

```bash
curl http://localhost:8000/health
```

## Liveness

```bash
curl http://localhost:8000/health/live
```

## Readiness

```bash
curl http://localhost:8000/health/ready
```

## Tickets

```bash
curl "http://localhost:8000/tickets?page=1&page_size=20"
```

## Ticket summary

```bash
curl http://localhost:8000/tickets/summary
```

## Audit summary

```bash
curl "http://localhost:8000/audit-log/summary?days=7"
```

## Audit flags

```bash
curl "http://localhost:8000/audit-log/flags?days=7"
```

## Agent performance

```bash
curl "http://localhost:8000/audit-log/agents?days=7"
```

---

# 39. Frontend Integration

The frontend communicates with the backend through HTTP requests.

Example:

```javascript
const response = await fetch(
    "http://localhost:8000/tickets?page=1&page_size=20",
    {
        headers: {
            "Authorization": `Bearer ${token}`,
            "Content-Type": "application/json"
        }
    }
);

const data = await response.json();
```

---

# 40. Frontend Error Handling

The frontend should handle:

```text
200
201
400
401
403
404
422
500
503
```

For a `422` validation error, inspect the `detail` field.

Example:

```javascript
if (!response.ok) {
    const error = await response.json();

    console.error("API error:", error);

    throw new Error(
        typeof error.detail === "string"
            ? error.detail
            : "Request validation failed."
    );
}
```

This prevents errors such as:

```text
Error: [object Object]
```

---

# 41. Development Startup

Activate the virtual environment:

### Windows PowerShell

```powershell
.venv\Scripts\Activate.ps1
```

Start the API:

```powershell
uvicorn app.main:app --reload
```

The API should start at:

```text
http://127.0.0.1:8000
```

---

# 42. Development Verification

After starting the server, verify:

```text
GET /health
GET /health/live
GET /health/ready
```

Then open:

```text
http://localhost:8000/docs
```

Verify that the required API groups are available.

---

# 43. Recommended Verification Order

Use this order when debugging the application:

```text
1. /health
       |
       v
2. /health/ready
       |
       v
3. Authentication
       |
       v
4. Documents
       |
       v
5. Query
       |
       v
6. Tickets
       |
       v
7. Audit Logs
       |
       v
8. Governance Dashboard
```

If `/health/ready` fails, fix the dependency problem before debugging dashboard APIs.

---

# 44. Common Problems

## 422 Unprocessable Entity

Usually means that the request body does not match the Pydantic schema.

Check:

```text
Required fields
Field names
Field types
Enum values
JSON format
```

---

## 401 Unauthorized

Possible causes:

```text
Missing JWT
Expired JWT
Invalid JWT
Incorrect Authorization header
```

Expected format:

```http
Authorization: Bearer <token>
```

---

## 403 Forbidden

The user is authenticated but does not have permission for the requested operation.

Check the user's role.

---

## 404 Not Found

Possible causes:

```text
Incorrect URL
Router not registered
Incorrect route prefix
Resource does not exist
```

Check:

```text
http://localhost:8000/docs
```

---

## 500 Internal Server Error

Check the FastAPI terminal logs.

The frontend error alone may not contain the actual Python exception.

---

## 503 Service Unavailable

Usually means a required dependency is unavailable.

Check:

```text
GET /health/ready
```

Then inspect:

```text
database
vector_store
llm
```

---

# 45. Production Considerations

Before production deployment:

- Use HTTPS.
- Use strong JWT secrets.
- Never commit API keys.
- Restrict CORS.
- Use production database credentials.
- Configure database connection pooling.
- Configure application logging.
- Configure monitoring.
- Configure health checks.
- Protect administrative endpoints.
- Protect reviewer operations.
- Validate uploaded documents.
- Limit upload size.
- Validate file types.
- Keep audit logs immutable where required.
- Rotate credentials regularly.

---

# 46. API Design Principles

The API follows these principles:

```text
RESTful endpoints
        +
Pydantic validation
        +
JWT authentication
        +
Role-based authorization
        +
SQLAlchemy persistence
        +
RAG retrieval
        +
Compliance verification
        +
Human escalation
        +
Auditability
        +
Health monitoring
```

The goal is to provide a traceable and controlled enterprise AI workflow rather than returning unverified LLM output directly to users.

---

# 47. Complete Request Lifecycle

```text
                    USER
                      |
                      v
              Authentication
                      |
                      v
                 FastAPI API
                      |
                      v
               Query Service
                      |
                      v
             Document Retrieval
                      |
                      v
                  FAISS
                      |
                      v
              Relevant Context
                      |
                      v
                LLM Provider
                      |
                      v
            Generated Response
                      |
                      v
          Compliance Verification
                      |
             +--------+--------+
             |                 |
             v                 v
          SAFE             FLAGGED
             |                 |
             v                 v
        Return User        Create Ticket
                               |
                               v
                         Human Reviewer
                               |
                    +----------+----------+
                    |                     |
                    v                     v
                 RESOLVED              REJECTED
                    |
                    v
                Audit Log
                    |
                    v
              Governance Dashboard
```

---

# 48. Final API Checklist

Before considering the application ready, verify:

- [ ] `/health` returns `200`
- [ ] `/health/live` returns `200`
- [ ] `/health/ready` returns `200`
- [ ] Database connection works
- [ ] FAISS index exists
- [ ] LLM configuration is available
- [ ] User registration works
- [ ] Login works
- [ ] JWT authentication works
- [ ] Documents can be uploaded
- [ ] Documents can be retrieved
- [ ] Enterprise queries work
- [ ] Compliance verification works
- [ ] Tickets can be created
- [ ] Tickets can be listed
- [ ] Ticket summary works
- [ ] Tickets can be assigned
- [ ] Tickets can be resolved
- [ ] Audit logs can be retrieved
- [ ] Audit summary works
- [ ] Compliance flags work
- [ ] Agent performance works
- [ ] Analyst permissions work
- [ ] Reviewer permissions work
- [ ] Admin permissions work
- [ ] Validation errors return `422`
- [ ] Unauthorized requests return `401`
- [ ] Forbidden requests return `403`
- [ ] Missing resources return `404`
- [ ] Dependency failures return `503`
- [ ] Secrets are not committed to Git
- [ ] `.env` is excluded from Git
- [ ] `.env.example` contains placeholders only