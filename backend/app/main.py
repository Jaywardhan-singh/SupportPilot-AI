from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.routes import api_router
from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.core.seed import init_db

settings = get_settings()
Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
Path(settings.chroma_path).mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    try:
        from app.utils.seed_samples import seed_sample_knowledge

        seed_sample_knowledge()
    except Exception:
        pass
    yield


app = FastAPI(
    title="SupportPilot AI",
    description="Enterprise AI support copilot for technical support teams",
    version="1.0.0",
    lifespan=lifespan,
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "service": "SupportPilot AI",
        "gemini_configured": bool(settings.google_api_key),
    }


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception) -> JSONResponse:
    detail = str(exc) if settings.environment == "development" else "Internal server error"
    return JSONResponse(status_code=500, content={"detail": detail})
