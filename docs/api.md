# API Reference

Base URL: `http://localhost:8000`

Auth: `Authorization: Bearer <jwt>` on all routes except `/health` and `/api/auth/login`.

## Auth

### POST `/api/auth/login`

```json
{ "email": "admin@supportpilot.ai", "password": "SupportPilot2026!" }
```

## Chat

### POST `/api/chat`

```json
{
  "conversation_id": null,
  "message": "Checkout times out",
  "attachment_ids": [],
  "tone": "professional",
  "generate_ticket": true,
  "generate_rca": true
}
```

### POST `/api/chat/stream`

SSE events: `agent`, `result`, `done`.

## Knowledge

- `GET /api/knowledge`
- `POST /api/knowledge` (multipart file)
- `DELETE /api/knowledge/{id}`
- `POST /api/knowledge/reindex`
- `POST /api/knowledge/search`

## Other

- `POST /api/upload`
- `POST /api/search`
- `GET|POST /api/tickets`
- `GET /api/history` · `GET /api/history/{id}`
- `GET /api/analytics`
- `GET|PATCH /api/settings`
- `POST /api/rca/{conversation_id}/export`
