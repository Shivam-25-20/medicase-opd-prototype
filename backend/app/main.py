import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from backend.app.config import settings
from backend.app.db.database import Base, engine, SessionLocal, get_db
from backend.app.db.seed import seed_database
from backend.app.api.v1.api import api_router
from backend.app.api.v1.endpoints.health import get_health_status

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("medicare")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing MediCare Integrated database tables...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        catalogs_only = settings.ENVIRONMENT == "production"
        seed_database(db, catalogs_only=catalogs_only)
    except Exception as e:
        logger.error(f"Error seeding database: {e}")
    finally:
        db.close()

    logger.info("MediCare Integrated backend initialized successfully.")
    yield
    logger.info("MediCare Integrated backend shutting down.")


app = FastAPI(
    title="MediCare Integrated OPD & Digital Prescription API",
    description=(
        "Academic Prototype: Integrated Hospital OPD Booking, Bilingual Kiosk Intake, "
        "AI Clinical History Summary, and Immutable Digital Prescription System.\n\n"
        "DISCLAIMER: EDUCATIONAL DEMONSTRATION ONLY. NOT A CLINICAL MEDICAL DEVICE. "
        "ALL DATA AND DOCUMENTS ARE 100% SYNTHETIC."
    ),
    version="2.0.0",
    lifespan=lifespan
)

allow_creds = "*" not in settings.CORS_ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=allow_creds,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/health", tags=["System Health"])
def root_health(db: Session = Depends(get_db)):
    """Top-level health endpoint for Render / cloud platform probes."""
    return get_health_status(db=db)


@app.get("/")
def root():
    return {
        "project": "MediCare Integrated OPD & Digital Prescription System",
        "scope": "General Hospital OPD (Non-Ayurvedic)",
        "type": "Educational Academic Prototype",
        "documentation": "/docs",
        "health_check": "/api/v1/health",
        "integration_status": "/api/v1/integrations/status",
        "disclaimer": "All records are synthetic. Not for live clinical use."
    }


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error processing {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "message": "An internal server error occurred. Check backend logs.",
            "errors": [str(exc)] if settings.ENVIRONMENT == "development" else ["Internal server error"]
        }
    )
