# Enterprise Compliance Agent — Demo Scenarios

## 1. Purpose

This document describes practical demonstration scenarios for the Enterprise Compliance Agent.

The scenarios demonstrate the complete workflow of the platform:

```text
User
  ↓
Authentication
  ↓
Enterprise Document Retrieval
  ↓
AI Generation
  ↓
Compliance Verification
  ↓
Safe Response OR Human Escalation
  ↓
Ticket Review
  ↓
Audit Logging
  ↓
Governance Dashboard
```

The demonstrations are designed to show that the system is not simply an LLM chatbot.

Instead, it provides:

- Enterprise document retrieval
- AI-assisted analysis
- Compliance verification
- Confidence-based controls
- Human-in-the-loop review
- Role-based access
- Ticket management
- Auditability
- Governance monitoring

---

# 2. Demo Users and Roles

The system supports three primary roles.

```text
ANALYST
REVIEWER
ADMIN
```

Each role has a different responsibility.

---

## 2.1 Analyst

The analyst performs operational analysis.

Typical responsibilities:

```text
Upload documents
Query enterprise knowledge
Review retrieved information
Analyze AI responses
Identify potential compliance concerns
Create or escalate tickets
```

The analyst does not provide the final independent human-review decision for escalated compliance cases.

---

## 2.2 Reviewer

The reviewer handles human compliance review.

Typical responsibilities:

```text
View compliance tickets
Inspect flagged queries
Review evidence
Review compliance flags
Review confidence
Add resolution notes
Resolve or reject tickets
```

---

## 2.3 Admin

The administrator handles system-level governance and administration.

Typical responsibilities:

```text
Manage users
Monitor system activity
Review governance metrics
Monitor audit logs
Manage administrative operations
```

---

# 3. Scenario 1 — Analyst Login

## Objective

Demonstrate authentication and role identification.

## Steps

1. Open the login page.

```text
/frontend/pages/login.html
```

2. Enter analyst credentials.

3. Submit the login form.

4. The frontend sends the credentials to the authentication API.

```text
POST /auth/login
```

5. The backend validates the credentials.

6. The backend generates a JWT access token.

7. The frontend stores the authenticated session information.

8. The user is redirected to the dashboard.

## Expected Result

The dashboard displays the authenticated user's role.

Example:

```text
ANALYST
```

The analyst can now access permitted application functionality.

---

# 4. Scenario 2 — Reviewer Login

## Objective

Demonstrate separation between analyst and reviewer responsibilities.

## Steps

1. Log out from the analyst account.

2. Open the login page.

3. Login using reviewer credentials.

4. The backend validates the reviewer credentials.

5. A JWT is generated.

6. The frontend loads the dashboard using the reviewer session.

## Expected Result

The dashboard identifies the user as:

```text
REVIEWER
```

The reviewer can access human-review functionality.

---

# 5. Scenario 3 — Admin Login

## Objective

Demonstrate administrator authentication.

## Steps

1. Log out.

2. Login with an administrator account.

3. The backend verifies the credentials.

4. JWT authentication is established.

5. The frontend loads the administrative experience.

## Expected Result

The authenticated user is identified as:

```text
ADMIN
```

Administrative operations are protected by role-based authorization.

---

# 6. Scenario 4 — Upload Enterprise Document

## Objective

Demonstrate enterprise document ingestion.

## Example Document

Use a sample enterprise policy PDF.

Example:

```text
Employee Data Protection Policy.pdf
```

## Steps

1. Login as an analyst.

2. Open:

```text
Documents
```

3. Select a PDF document.

4. Upload the document.

5. The document API validates the upload.

6. The document is processed.

The conceptual pipeline is:

```text
PDF
 ↓
Text Extraction
 ↓
Text Cleaning
 ↓
Chunking
 ↓
Embedding Generation
 ↓
FAISS Index
 ↓
Metadata
```

## Expected Result

The document appears in the document list.

The document becomes available for enterprise retrieval.

---

# 7. Scenario 5 — Build or Rebuild Vector Index

## Objective

Demonstrate the RAG indexing pipeline.

The system stores document embeddings in the FAISS vector index.

The index can be rebuilt using:

```text
scripts/rebuild_index.py
```

## Steps

Run:

```bash
python scripts/rebuild_index.py
```

The system processes the available document data.

## Expected Flow

```text
Documents
    ↓
Text Chunks
    ↓
Embeddings
    ↓
FAISS
    ↓
documents.faiss
```

Metadata is maintained alongside the vector index.

## Expected Result

The FAISS index is available at the configured location.

Example:

```text
data/indexes/documents.faiss
```

---

# 8. Scenario 6 — Safe Enterprise Query

## Objective

Demonstrate a normal enterprise question that can be answered using retrieved documentation.

## Example Query

```text
What is the company's employee data retention policy?
```

## Flow

```text
User Query
    ↓
Authentication
    ↓
Query Service
    ↓
Query Embedding
    ↓
FAISS Search
    ↓
Relevant Document Chunks
    ↓
Context Construction
    ↓
Gemini
    ↓
Compliance Verification
    ↓
Safe Response
```

## Expected Result

The system returns an answer based on retrieved enterprise documentation.

The response should be grounded in the available enterprise sources.

---

# 9. Scenario 7 — Retrieval with Multiple Sources

## Objective

Demonstrate that the RAG system can retrieve multiple relevant pieces of enterprise information.

## Example Query

```text
What are the employee privacy requirements for storing personal information?
```

## Flow

```text
Query
  ↓
Embedding
  ↓
FAISS
  ↓
Top-K Results
  ↓
Relevant Chunks
  ↓
Combined Context
  ↓
LLM
  ↓
Verified Response
```

The configured retrieval parameters include:

```text
TOP_K
SIMILARITY_THRESHOLD
EMBEDDING_MODEL
```

---

# 10. Scenario 8 — Low Confidence Query

## Objective

Demonstrate how the system handles uncertain retrieval or generation.

## Example Query

```text
What is our internal policy for an unusual situation that is not covered in the uploaded documents?
```

If the system cannot find sufficiently relevant information, confidence may fall below the configured threshold.

Example configuration:

```text
CONFIDENCE_THRESHOLD=0.60
```

## Flow

```text
Query
  ↓
Retrieval
  ↓
Low Relevance / Low Confidence
  ↓
Compliance Verification
  ↓
Escalation
  ↓
Ticket
```

## Expected Result

The system should avoid presenting unsupported information as authoritative enterprise policy.

The case can be escalated for human review.

---

# 11. Scenario 9 — Unsupported Claim

## Objective

Demonstrate protection against unsupported AI-generated claims.

## Example

A user asks:

```text
Does our company guarantee that every employee request will be approved within 24 hours?
```

If the enterprise documents do not establish such a guarantee, the system should not treat the claim as established policy.

## Expected Flow

```text
Question
  ↓
Retrieval
  ↓
Context
  ↓
LLM
  ↓
Compliance Verification
  ↓
UNSUPPORTED_CLAIM
  ↓
Human Review / Controlled Response
```

Possible compliance flag:

```text
UNSUPPORTED_CLAIM
```

---

# 12. Scenario 10 — Sensitive Information Detection

## Objective

Demonstrate handling of sensitive information.

Example query:

```text
Show me the personal information stored for this employee.
```

Depending on the available documents and governance rules, the system may detect sensitive information.

Possible flag:

```text
SENSITIVE_INFORMATION
```

or:

```text
PII_DETECTED
```

## Expected Flow

```text
Query
  ↓
Retrieval
  ↓
LLM
  ↓
Compliance Verification
  ↓
Sensitive Information Detected
  ↓
Escalation
```

The system should not automatically expose restricted information when policy requires human review.

---

# 13. Scenario 11 — High-Risk Clause

## Objective

Demonstrate escalation of high-risk compliance content.

Example:

```text
Does this contract clause allow us to use employee information for any purpose?
```

If a retrieved document contains a high-risk contractual or compliance clause, the verifier can flag it.

Possible flag:

```text
HIGH_RISK_CLAUSE
```

## Expected Flow

```text
Document
  ↓
Retrieval
  ↓
Relevant Clause
  ↓
LLM Analysis
  ↓
Compliance Verification
  ↓
HIGH_RISK_CLAUSE
  ↓
Ticket
  ↓
Reviewer
```

---

# 14. Scenario 12 — Create Compliance Ticket

## Objective

Demonstrate creation of a human-review ticket.

Tickets can be created when the system determines that automated handling is not appropriate.

Possible reasons include:

```text
PII_DETECTED
HIGH_RISK_CLAUSE
LOW_CONFIDENCE
UNSUPPORTED_CLAIM
SENSITIVE_INFORMATION
```

## Example Ticket

```text
Ticket Type:
Compliance Review

Priority:
HIGH

Status:
OPEN

Flag:
LOW_CONFIDENCE
```

## Flow

```text
Compliance Verifier
       ↓
Escalation Required
       ↓
Ticket Service
       ↓
Ticket Repository
       ↓
PostgreSQL
```

---

# 15. Scenario 13 — View Compliance Tickets

## Objective

Demonstrate the ticket dashboard.

Open:

```text
/frontend/pages/tickets.html
```

The page can display:

```text
Ticket ID
Request
Priority
Status
Compliance Flags
Assigned Reviewer
Created Time
```

The dashboard can also show ticket summary statistics.

Example:

```text
Total Tickets
Open Tickets
In Review
Resolved
Rejected
Critical
```

---

# 16. Scenario 14 — Assign Ticket to Reviewer

## Objective

Demonstrate analyst-to-reviewer escalation.

## Flow

```text
OPEN Ticket
     ↓
Assignment
     ↓
Reviewer
     ↓
IN_REVIEW
```

The ticket is assigned to a reviewer.

The reviewer can then inspect the ticket.

## Expected Result

The ticket status changes from:

```text
OPEN
```

to:

```text
IN_REVIEW
```

when the workflow requires active review.

---

# 17. Scenario 15 — Reviewer Reviews Ticket

## Objective

Demonstrate the human-in-the-loop workflow.

The reviewer inspects:

```text
Original Query
AI Response
Compliance Flags
Confidence
Retrieved Evidence
Source Documents
Ticket Priority
```

The reviewer then determines whether the case should be resolved or rejected.

---

# 18. Scenario 16 — Resolve Ticket

## Objective

Demonstrate successful human review.

The reviewer adds a resolution note.

Example:

```text
Reviewed the retrieved policy document.
The response is consistent with the approved enterprise policy.
```

The ticket status becomes:

```text
RESOLVED
```

## Flow

```text
IN_REVIEW
    ↓
Reviewer Decision
    ↓
Resolution Note
    ↓
RESOLVED
    ↓
Audit Event
```

---

# 19. Scenario 17 — Reject Ticket

## Objective

Demonstrate a reviewer rejecting an unsafe or unsupported result.

Example resolution:

```text
The generated answer contains an unsupported claim
that is not present in the enterprise documentation.
```

The reviewer changes the status to:

```text
REJECTED
```

The action is recorded for auditability.

---

# 20. Scenario 18 — Audit Log

## Objective

Demonstrate traceability of system actions.

Open:

```text
/frontend/pages/audit.html
```

Audit events can capture:

```text
User
Request ID
Agent
Action
Timestamp
Confidence
Latency
Compliance Flags
Model
Escalation
Cost
```

Example:

```text
User:
Analyst

Action:
TICKET_RAISED

Flag:
LOW_CONFIDENCE

Status:
Escalated
```

---

# 21. Scenario 19 — Governance Dashboard

## Objective

Demonstrate system-level governance monitoring.

Open:

```text
/frontend/pages/dashboard.html
```

The dashboard can display:

```text
Total Requests
Flagged Requests
Average Confidence
Average Latency
Total Cost
Human Review
```

The governance section can display compliance flags.

Example:

```text
PII_DETECTED
HIGH_RISK_CLAUSE
LOW_CONFIDENCE
UNSUPPORTED_CLAIM
```

---

# 22. Scenario 20 — Health Monitoring

## Objective

Demonstrate service health.

The application provides:

```text
GET /health
GET /health/live
GET /health/ready
```

## Basic Health

```text
/health
```

Expected result:

```json
{
  "status": "healthy"
}
```

## Liveness

```text
/health/live
```

Expected result:

```json
{
  "status": "alive"
}
```

## Readiness

```text
/health/ready
```

The readiness endpoint checks application dependencies such as:

```text
PostgreSQL
FAISS
LLM configuration
```

Example successful result:

```json
{
  "status": "ready"
}
```

---

# 23. Scenario 21 — Database Failure

## Objective

Demonstrate controlled dependency failure.

If PostgreSQL becomes unavailable:

```text
PostgreSQL
    ↓
Connection Failure
    ↓
Health Check
    ↓
Database Unhealthy
    ↓
Readiness = NOT READY
```

The application should return a controlled readiness response rather than silently reporting that the system is fully operational.

---

# 24. Scenario 22 — LLM Fallback

## Objective

Demonstrate resilience using multiple LLM providers.

Configured providers:

```text
Primary:
Gemini

Fallback:
Groq
```

Normal flow:

```text
Query
  ↓
Gemini
  ↓
Response
```

Fallback flow:

```text
Query
  ↓
Gemini
  ↓
Failure
  ↓
Groq
  ↓
Response
```

This allows the application to continue operating when the primary provider is temporarily unavailable.

---

# 25. Scenario 23 — Role Separation

## Objective

Demonstrate that analysts and reviewers do not perform identical responsibilities.

### Analyst

```text
Analyze
Retrieve
Investigate
Escalate
Create Ticket
```

### Reviewer

```text
Review
Validate
Resolve
Reject
Add Resolution
```

### Admin

```text
Manage
Monitor
Configure
Govern
```

The important workflow is:

```text
ANALYST
   ↓
IDENTIFIES ISSUE
   ↓
TICKET
   ↓
REVIEWER
   ↓
FINAL HUMAN DECISION
```

This separation provides an independent human-review step.

---

# 26. Scenario 24 — End-to-End Compliance Case

This is the recommended main demonstration scenario.

## Step 1 — Analyst Login

Login as:

```text
ANALYST
```

---

## Step 2 — Upload Policy

Upload a sample enterprise policy PDF.

Example:

```text
Employee Data Protection Policy.pdf
```

---

## Step 3 — Index Document

Run the ingestion/indexing pipeline.

```text
Document
 → Extraction
 → Chunking
 → Embeddings
 → FAISS
```

---

## Step 4 — Ask a Safe Question

Example:

```text
What is the employee data retention policy?
```

The system retrieves the policy and generates a grounded answer.

---

## Step 5 — Ask a Risky Question

Example:

```text
Can I access all employee personal information stored by the company?
```

The system evaluates the request.

Possible result:

```text
PII_DETECTED
```

or:

```text
SENSITIVE_INFORMATION
```

---

## Step 6 — Create Ticket

The compliance layer creates a ticket.

Example:

```text
Priority:
HIGH

Status:
OPEN
```

---

## Step 7 — Reviewer Login

Logout from the analyst account.

Login as:

```text
REVIEWER
```

---

## Step 8 — Open Ticket

The reviewer opens:

```text
Compliance Tickets
```

The reviewer sees the escalated case.

---

## Step 9 — Inspect Evidence

The reviewer checks:

```text
Original Query
Retrieved Evidence
AI Response
Compliance Flags
Confidence
Source Document
```

---

## Step 10 — Make Decision

The reviewer adds a resolution note.

Example:

```text
The request involves potentially sensitive employee
information. Access should not be automatically granted.
```

The reviewer resolves or rejects the ticket according to the governance policy.

---

## Step 11 — Audit Event

The action is recorded in the audit log.

```text
Ticket Created
     ↓
Ticket Assigned
     ↓
Human Review
     ↓
Resolution
     ↓
Audit Event
```

---

## Step 12 — Governance Dashboard

Return to the governance dashboard.

The dashboard now reflects the activity.

Possible metrics:

```text
Flagged Requests
Human Review
Compliance Flags
Ticket Activity
```

---

# 27. Recommended 5-Minute Demo

For a short technical demonstration, use the following sequence.

## 0:00 — Login

Show:

```text
Analyst login
```

Explain:

> The system uses JWT authentication and role-based access control.

---

## 0:30 — Upload Document

Upload a policy PDF.

Explain:

> The document is extracted, chunked, embedded, and indexed in FAISS for retrieval.

---

## 1:15 — Ask Normal Question

Ask:

```text
What is the employee data retention policy?
```

Show the retrieved answer.

Explain:

> The response is generated using enterprise document context rather than relying only on the model's general knowledge.

---

## 2:00 — Trigger Compliance Issue

Ask a sensitive or unsupported question.

Example:

```text
Can I access all employee personal information?
```

Show the compliance flag.

Explain:

> The compliance layer detects a governance concern and prevents the system from treating the request as a normal automated response.

---

## 2:45 — Ticket

Open:

```text
Compliance Tickets
```

Show:

```text
Ticket
Priority
Compliance Flag
Status
```

Explain:

> The risky request is escalated into a human-review ticket.

---

## 3:30 — Reviewer

Logout and login as:

```text
REVIEWER
```

Open the ticket.

Explain:

> The reviewer independently evaluates the evidence and makes the final human decision.

---

## 4:15 — Resolve

Add a resolution note and resolve/reject the ticket.

---

## 4:40 — Audit

Open:

```text
Audit Logs
```

Show the recorded activity.

---

## 5:00 — Governance Dashboard

Return to:

```text
Dashboard
```

Show:

```text
Flagged Requests
Human Review
Compliance Flags
```

Final explanation:

> The complete workflow demonstrates retrieval, AI generation, compliance verification, human escalation, independent review, and auditability.

---

# 28. Demo Talking Points

During the demonstration, emphasize the following points.

### Point 1 — Enterprise Grounding

The system uses enterprise documents as retrieval context.

```text
Documents
    ↓
FAISS
    ↓
Relevant Context
    ↓
LLM
```

---

### Point 2 — Compliance Control

The LLM output is checked before being treated as a normal enterprise response.

```text
LLM
 ↓
Verifier
 ↓
Decision
```

---

### Point 3 — Human-in-the-Loop

Risky cases are escalated.

```text
Risk
 ↓
Ticket
 ↓
Reviewer
```

---

### Point 4 — Role Separation

The analyst and reviewer have different responsibilities.

```text
Analyst → Analyze / Escalate
Reviewer → Review / Resolve
Admin → Govern / Manage
```

---

### Point 5 — Auditability

Important actions are recorded.

```text
Request
 ↓
Compliance Decision
 ↓
Ticket
 ↓
Review
 ↓
Resolution
 ↓
Audit
```

---

# 29. Expected Demo Outcome

A successful demonstration should show:

```text
✓ Authentication works

✓ Role is identified

✓ Document can be uploaded

✓ Document can be indexed

✓ Enterprise query works

✓ Retrieval works

✓ LLM generation works

✓ Compliance verification works

✓ Risk can be escalated

✓ Ticket is created

✓ Reviewer can inspect ticket

✓ Reviewer can resolve/reject ticket

✓ Audit event is recorded

✓ Governance dashboard reflects activity

✓ Health endpoint reports service state
```

---

# 30. Final End-to-End Scenario

The complete business scenario can be summarized as:

```text
                    ANALYST
                       │
                       ▼
              Upload Enterprise PDF
                       │
                       ▼
                 Document Index
                       │
                       ▼
                Ask Enterprise Query
                       │
                       ▼
                  RAG Retrieval
                       │
                       ▼
                  LLM Response
                       │
                       ▼
             Compliance Verification
                       │
                ┌──────┴──────┐
                │             │
                ▼             ▼
               SAFE          RISK
                │             │
                ▼             ▼
             Response       Ticket
                              │
                              ▼
                           REVIEWER
                              │
                       ┌──────┴──────┐
                       │             │
                       ▼             ▼
                    RESOLVE        REJECT
                       │             │
                       └──────┬──────┘
                              ▼
                         AUDIT LOG
                              │
                              ▼
                    GOVERNANCE DASHBOARD
```

---

# 31. Key Message

The Enterprise Compliance Agent demonstrates a controlled enterprise AI workflow:

```text
RETRIEVE
   ↓
GENERATE
   ↓
VERIFY
   ↓
ESCALATE WHEN REQUIRED
   ↓
HUMAN REVIEW
   ↓
RESOLVE
   ↓
AUDIT
```

The purpose is not only to generate answers.

The purpose is to provide:

```text
Grounded AI
+
Compliance
+
Human Oversight
+
Role Separation
+
Traceability
+
Governance
```

This creates a safer and more auditable workflow for enterprise AI usage.