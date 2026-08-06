from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import AppException, app_exception_handler, unhandled_exception_handler
from app.core.logging import setup_logging, logger
from app.models import User, Role, Permission  # noqa: F401  # ensures all mappers are configured at startup

setup_logging()

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
)

app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

app.include_router(api_router, prefix="/api/v1")


@app.on_event("startup")
def on_startup() -> None:
    logger.info(f"{settings.PROJECT_NAME} starting up in {settings.ENVIRONMENT} mode")


@app.get("/health", tags=["health"])
def health_check():
    return {"status": "ok"}