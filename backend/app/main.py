from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.database.session import engine
from app.services.auth.routes import router as auth_router
from app.services.fees import models as fee_models  # noqa: F401
from app.services.fees.routes import router as fees_router
from app.services.payments import models as payment_models  # noqa: F401
from app.services.payments.routes import (
    router as payments_router,
)
from app.services.receipts import models as receipt_models  # noqa: F401
from app.services.receipts.routes import router as receipts_router
from app.services.scholarships import models as scholarship_models  # noqa: F401
from app.services.scholarships.routes import (
    router as scholarships_router,
)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=("Fee and Financial Management System for ERP"),
)
app.include_router(auth_router)
app.include_router(fees_router)
app.include_router(payments_router)
app.include_router(receipts_router)
app.include_router(scholarships_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "message": "Welcome to EduFinance ERP",
    }


@app.get("/api/health")
def health_check():
    return {"status": "healthy", "service": "EduFinance Backend"}


@app.get("/api/health/database")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "PostgreSQL",
            "connection": "successful",
        }

    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database connection failed")
