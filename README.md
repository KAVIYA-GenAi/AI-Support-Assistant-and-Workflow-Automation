# AI Support Assistant & Workflow Automation

An enterprise backend service for automated customer and employee support. Built with **FastAPI**, **SQLAlchemy**, and an **OpenAI-compatible LLM orchestration layer**, the service combines grounded knowledge retrieval, session-aware conversation memory, role-based access filtering, and external ticket/order workflow lookups.

---

## Key Capabilities

- **Grounded Enterprise Support API (`POST /api/v1/chat`)**: Answers customer and employee queries strictly from verified knowledge records and live external workflow lookups.
- **Role-Based Knowledge Isolation**: Filters knowledge base articles by audience (`customer`, `employee`, `all`) so internal IT/HR policies are never exposed to external customers.
- **Workflow Action Detection & External REST Integration**: Automatically extracts structured reference IDs (e.g., `ORD-12345`, `TKT-901`) and queries external ticketing/ERP APIs.
- **Resilient LLM Orchestration**: Supports any OpenAI-compatible chat-completions endpoint with exponential retry backoff and a deterministic local fallback mode when API keys are omitted or upstream services are unavailable.
- **Knowledge Management Endpoints (`GET/POST /api/v1/knowledge`)**: Manage support knowledge articles dynamically via REST.
- **Production Observability & Security**: Request correlation IDs (`X-Request-ID`), latency logging, optional `X-API-Key` authentication, strict CORS origin configuration, and non-root Docker execution.

---

## System Architecture

```text
Client Application
       │
       ▼
FastAPI Gateway (/api/v1/chat)  ──► X-API-Key Auth & Request Tracing
       │
       ▼
  ChatService
   ├──► KnowledgeService ──► SQL Knowledge Base (Audience-Filtered Scoring)
   ├──► IntegrationService ──► External Order / Ticket REST API
   ├──► Conversation Store ──► Session History (SQL)
   └──► Prompt Builder ────► LLMService (Retry + Deterministic Fallback)