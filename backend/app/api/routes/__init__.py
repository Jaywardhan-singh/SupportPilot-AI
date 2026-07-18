from fastapi import APIRouter

from app.api.routes import analytics_settings, auth, chat, knowledge, search, tickets_history, upload

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(chat.router)
api_router.include_router(upload.router)
api_router.include_router(knowledge.router)
api_router.include_router(search.router)
api_router.include_router(tickets_history.router)
api_router.include_router(analytics_settings.router)
