from contextlib import asynccontextmanager
import threading

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.core.api import API_PREFIX
from app.core.exception_handlers import (
    generic_exception_handler,
    validation_exception_handler,
)
from app.core.logger import logger
from app.core.middleware import RequestLoggingMiddleware
from app.core.model_loader import loader
from app.core.scheduler import start_scheduler, scheduler
from app.routes.api import api_router
from app.services.city_sync_service import city_sync_service


def _background_warmup():
    try:
        loader.ensure_loaded()
        logger.info("Running background station & city sync...")
        city_sync_service.sync_all()
        logger.info("Background warmup sync complete.")
    except Exception as e:
        logger.warning(f"Background warmup warning: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting scheduler and non-blocking ML/data warmup...")
    start_scheduler()
    threading.Thread(target=_background_warmup, daemon=True).start()
    logger.info("API Ready.")
    yield
    logger.info("Stopping scheduler...")
    try:
        if scheduler.running:
            scheduler.shutdown(wait=False)
    except Exception:
        pass
    logger.info("API stopped.")


app = FastAPI(
    title="Urban Air Quality Intelligence API",
    version="1.1.0",
    lifespan=lifespan,
)

app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://aero-variance.vercel.app",
        "https://www.aero-variance.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(RequestLoggingMiddleware)


@app.get("/")
def root():
    return {
        "service": "Urban Air Quality Intelligence API",
        "version": "1.1.0",
        "docs": "/docs",
        "api": "/api/v1",
        "status": "running",
        "model_loaded": loader.is_loaded(),
        "model_load_time_ms": loader.load_time_ms,
    }


app.include_router(api_router, prefix=API_PREFIX)
