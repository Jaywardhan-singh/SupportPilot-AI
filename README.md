# SupportPilot AI

**Enterprise AI Technical Support Engineer** — FlowZint AI Hackathon 2026

SupportPilot AI is not a chatbot. It is a multi-agent technical support platform that investigates customer issues the way a staff support engineer would: classify intent, plan work, search documentation, analyze logs, read screenshots, reason with guardrails, generate RCA reports, create tickets, and draft customer replies.

---

## Project Overview

Companies spend millions on repetitive support work. SupportPilot AI automates:

- Reading complaints, logs, and screenshots
- Searching product documentation (RAG)
- Debugging and explaining fixes
- Creating Jira / GitHub / Linear / ServiceNow tickets
- Writing professional customer responses
- Exporting Root Cause Analysis PDFs

**Primary users:** SaaS companies, cloud providers, API platforms, enterprise vendors, internal IT.

---

## Architecture Diagram

```mermaid
flowchart TB
  UI[Next.js Dashboard] -->|REST_SSE| API[FastAPI Gateway]
  API --> Auth[JWT Auth]
  API --> Super[Supervisor Agent]
  Super --> Intent[Intent]
  Intent --> Plan[Planner]
  Plan --> Doc[Documentation RAG]
  Plan --> Log[Log Analysis]
  Plan --> Vision[Vision Gemini]
  Doc --> Reason[Reasoning]
  Log --> Reason
  Vision --> Reason
  Reason --> RCA[Root Cause]
  Reason --> Ticket[Ticket Generator]
  Reason --> Resp[Response Generator]
  Doc --> Chroma[(ChromaDB)]
  API --> SQLite[(SQLite)]
```

See also: [docs/architecture.md](docs/architecture.md), [docs/agents.md](docs/agents.md), [docs/api.md](docs/api.md)

---

## Features

1. Conversational multi-turn AI support with memory and follow-up questions
2. Log analyzer (`.log`, `.txt`, `.json`, `.csv`) — exceptions, stacks, recurring errors
3. Documentation RAG — PDF / DOCX / Markdown / HTML with citations
4. Screenshot understanding via Gemini Vision
5. RCA generator with PDF export
6. Multi-format ticket generator (Jira, GitHub, Linear, ServiceNow)
7. Customer reply generator (6 tones)
8. Suggested solutions with confidence scores
9. Dashboard, analytics, knowledge base, history, settings
10. Dark-mode enterprise UI (Linear / Vercel inspired)

---

## Tech Stack

| Layer | Stack |
|---|---|
| Frontend | Next.js 15, React 19, TypeScript, Tailwind, shadcn-style UI, React Query, Framer Motion, Recharts |
| Backend | Python, FastAPI, LangGraph-style orchestration, LangChain ecosystem, Pydantic, Uvicorn |
| AI | Gemini (Flash/Pro), Gemini Vision, Gemini embeddings |
| Data | SQLite, ChromaDB |
| Ops | Docker Compose, JWT auth, rate limiting |

---

## Folder Structure

```text
FlowZint/
├── frontend/          # Next.js app
├── backend/           # FastAPI + agents + RAG
├── docs/              # Architecture, API, agents, samples
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Installation

### Prerequisites

- Node.js 20+
- Python 3.10+
- Google Gemini API key (optional for heuristic offline demo mode)

### 1. Environment

```bash
cp .env.example .env
# Edit GOOGLE_API_KEY=...
```

### 2. Backend

```bash
cd backend
python -m venv .venv

# Windows
.\.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Demo login is seeded automatically:

- Email: `admin@supportpilot.ai`
- Password: `SupportPilot2026!`

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000)

### Docker

```bash
cp .env.example .env
docker compose up --build
```

---

## Screenshots Placeholder

> Add screenshots after local demo:
>
> - `docs/screenshots/landing.png`
> - `docs/screenshots/dashboard.png`
> - `docs/screenshots/chat.png`
> - `docs/screenshots/knowledge.png`
> - `docs/screenshots/analytics.png`

---

## Demo Instructions

1. Sign in with the demo admin credentials.
2. Open **Knowledge Base** → upload `docs/sample-kb/checkout-api-troubleshooting.md` → confirm indexed.
3. Open **New Chat** → attach `docs/sample-logs/checkout-timeout.log`.
4. Ask: *Customers cannot complete checkout — payment times out after 30 seconds.*
5. Inspect agent trace, confidence, suggested fixes, ticket payload, and customer reply.
6. Export RCA PDF from the diagnosis panel.
7. Visit **Analytics** and **Dashboard** for operational metrics.

Without `GOOGLE_API_KEY`, the platform still runs using deterministic parsers + heuristic agents (great for UI demos). With a key, Gemini powers intent, vision, reasoning, and richer answers.

---

## API Map

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/auth/login` | JWT login |
| POST | `/api/chat` | Sync multi-agent chat |
| POST | `/api/chat/stream` | SSE agent events + result |
| POST | `/api/upload` | Logs / images / files |
| CRUD | `/api/knowledge` | Knowledge base + reindex |
| POST | `/api/search` | Semantic search |
| GET/POST | `/api/tickets` | Ticket list / generate |
| GET | `/api/history` | Conversations |
| GET | `/api/analytics` | Metrics |
| GET/PATCH | `/api/settings` | Preferences |
| POST | `/api/rca/{id}/export` | RCA PDF |

---

## Multi-Agent Flow

Supervisor → Intent → Planner → (Documentation ∥ Log ∥ Vision) → Reasoning → Root Cause → Ticket → Response

If documentation coverage is `none` and no log/vision evidence exists, Reasoning forces follow-up questions instead of hallucinating.

---

## Future Improvements

- Live streaming token generation per agent node
- Redis-backed rate limits and conversation queues
- Native OAuth (Okta / Google Workspace)
- Auto-create Jira + Linear via official APIs
- Evaluation harness (faithfulness / citation precision)
- Multi-tenant org isolation

---

## Hackathon Scoring Alignment

| Criterion | Weight | Approach |
|---|---|---|
| Model Innovation | 30% | Multi-agent Gemini + Vision + RAG + confidence gating |
| Real-world applicability | 25% | Logs, screenshots, tickets, RCA, customer replies |
| Architecture | 25% | Supervisor orchestration, typed schemas, DI, clear modules |
| Documentation | 20% | README + architecture/API/agents docs + demo path |

---

## License

Built for FlowZint AI Hackathon 2026.
