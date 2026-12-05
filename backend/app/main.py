import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core import model_registry  # noqa: F401  (registers all models)
from app.core.config import settings
from app.core.database import engine
from app.modules.auth.routes import router as auth_router
from app.modules.bookings.analytics import router as analytics_router
from app.modules.bookings.lifecycle import router as booking_lifecycle_router
from app.modules.bookings.routes import router as bookings_router
from app.modules.businesses.routes import router as business_router
from app.modules.notifications.routes import router as notifications_router
from app.modules.payments.routes import router as payments_router
from app.modules.public.routes import router as public_router
from app.modules.reviews.routes import router as reviews_router


logger = logging.getLogger(__name__)

app = FastAPI(
    title="Bookly API",
    description="Business Booking Platform",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Order matters only where paths overlap; keep lifecycle before business.
app.include_router(booking_lifecycle_router, prefix="/api")
app.include_router(analytics_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(business_router, prefix="/api")
app.include_router(bookings_router, prefix="/api")
app.include_router(payments_router, prefix="/api")
app.include_router(notifications_router, prefix="/api")
app.include_router(reviews_router, prefix="/api")
# public_router already carries its own "/api/public" prefix.
app.include_router(public_router)


@app.get("/")
def root():
    return {
        "message": "Welcome to Bookly",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": settings.app_name
    }


@app.get("/health/db")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

    except SQLAlchemyError:
        logger.exception("Database health check failed")
        raise HTTPException(
            status_code=503,
            detail="Database connection failed"
        )

    return {
        "status": "connected",
        "database": "PostgreSQL",
        "message": "Database connection successful"
    }
