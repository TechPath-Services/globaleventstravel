"""
FastAPI application entry point.
Global Events Travels API
"""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import event
from sqlalchemy.orm import Session as OrmSession

from app.api.v1.router import api_router
from app.core.config import settings
from app.db.base import Base
from app.db.session import engine
from app.services.public_cache import clear_public_cache


@event.listens_for(OrmSession, "after_commit")
def _invalidate_public_trek_cache(session):
    """Batch and trek edits become visible on the public site within one request."""
    clear_public_cache()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.
    Creates database tables on startup.
    Supports both Alembic migrations and create_all() fallback.
    """
    # Ensure data directory exists for SQLite
    if settings.is_sqlite:
        os.makedirs("data", exist_ok=True)

    # Import all models to register them
    from app.db.models import (
        BlogPost,
        Booking,
        ContactMessage,
        EmailLog,
        Expedition,
        FormWebhookDelivery,
        SeoPage,
        SeoPagePreview,
        SeoPageRevision,
        SeoRedirect,
        Guide,
        Lead,
        Media,
        Office,
        Testimonial,
        Trek,
        TrekFAQ,
    )

    # Use Alembic migrations if enabled, otherwise use create_all()
    if settings.USE_ALEMBIC_MIGRATIONS:
        try:
            from alembic import command
            from alembic.config import Config

            alembic_cfg = Config("alembic.ini")
            # Run migrations to head
            command.upgrade(alembic_cfg, "head")
        except Exception as e:
            # Fallback to create_all() if Alembic fails
            print(f"Warning: Alembic migration failed, falling back to create_all(): {e}")
            Base.metadata.create_all(bind=engine)
    else:
        # Default behavior: use create_all() for backward compatibility
        Base.metadata.create_all(bind=engine)

    from app.db.schema_patch import ensure_additive_columns, ensure_lookup_indexes

    ensure_additive_columns(engine)
    ensure_lookup_indexes(engine)

    webhook_stop = None
    if settings.FORM_WEBHOOK_WORKER:
        from app.services.form_webhook.worker import start_worker

        webhook_stop = start_worker()

    yield

    if webhook_stop is not None:
        from app.services.form_webhook.worker import stop_worker

        stop_worker(webhook_stop)


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
    ## Global Events Travels API
    
    Backend API for the Global Events Travels website.
    
    ### Features
    - **Treks**: Browse and manage trekking packages
    - **Expeditions**: Mountaineering expeditions
    - **Guides**: Trek/expedition leaders
    - **Bookings**: Trek reservations
    - **Leads**: Lead capture from forms
    - **Contact**: Contact form submissions
    - **Testimonials**: Customer reviews
    - **Blog**: Travel blog posts
    - **Offices**: Company locations
    
    ### Authentication
    Currently public API. Authentication can be added later.
    """,
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


# Root endpoint
@app.get("/")
def root():
    """Root endpoint with API information."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "redoc": "/redoc",
        "api": settings.API_V1_PREFIX,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )
