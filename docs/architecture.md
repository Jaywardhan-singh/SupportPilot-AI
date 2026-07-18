# Architecture

## High-level

SupportPilot AI separates **presentation**, **API**, **multi-agent orchestration**, **RAG**, and **persistence**.

```mermaid
flowchart LR
  FE[frontend] --> BE[backend_FastAPI]
  BE --> Agents[agents_package]
  BE --> RAG[rag_package]
  BE --> Services[services]
  Agents --> LLM[Gemini]
  RAG --> Chroma[ChromaDB]
  Services --> DB[SQLite]
```

## Request lifecycle (chat)

1. JWT auth + rate limit
2. Persist user message
3. Load attachments (logs/images)
4. Build `ChatState`
5. Run supervisor graph
6. Persist assistant structured message
7. Optionally create ticket + analytics event
8. Return `ChatResponse`

## Guardrails

- Upload MIME/extension allowlist + size cap
- Doc agent must cite retrieved context; `coverage: none` when empty
- Reasoning lowers confidence and asks follow-ups when evidence is weak
- Secrets only in `.env`

## Persistence

- **SQLite**: users, conversations, messages, documents, tickets, analytics, settings
- **ChromaDB**: knowledge chunk embeddings
- **Filesystem**: uploaded binaries under `backend/storage/uploads`
