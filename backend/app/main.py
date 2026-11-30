"""FastAPI application entrypoint for MediCase backend."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.router import api_router
from app.api.routes.health import health_check
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.common import ApiErrorResponse, ApiResponse, ErrorDetail
from app.schemas.health import HealthStatusData


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Prepare non-public upload storage directory on startup."""
    cfg: Settings = getattr(app.state, "settings", get_settings())
    Path(cfg.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    yield


def create_app(settings_override: Settings | None = None) -> FastAPI:
    """Application factory configured with CORS, exception handlers, and v1 routes."""
    settings = settings_override or get_settings()

    is_prod = settings.APP_ENV == "production"
    app = FastAPI(
        title=f"{settings.APP_NAME} — General Hospital OPD Case-Taking API",
        description=(
            "Academic prototype for bilingual OPD case-taking, triage documentation, "
            "OCR text review, and AI-assisted structured history drafting."
        ),
        version="0.2.0",
        lifespan=lifespan,
        docs_url=None if is_prod else "/docs",
        redoc_url=None,
        openapi_url=None if is_prod else "/openapi.json",
    )
    app.state.settings = settings
    if settings_override is not None:
        app.dependency_overrides[get_settings] = lambda: settings

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), geolocation=()")
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-CSRF-Token", "X-Kiosk-Token"],
    )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
        body = ApiErrorResponse(
            error=ErrorDetail(
                code=f"HTTP_{exc.status_code}",
                message=str(exc.detail),
            )
        )
        return JSONResponse(status_code=exc.status_code, content=body.model_dump(), headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        first_err = exc.errors()[0] if exc.errors() else {"msg": "Invalid request payload."}
        loc = ".".join(str(part) for part in first_err.get("loc", []))
        msg = first_err.get("msg", "Invalid request payload.")
        detail = f"{loc}: {msg}" if loc else msg
        body = ApiErrorResponse(error=ErrorDetail(code="VALIDATION_ERROR", message=detail))
        return JSONResponse(status_code=422, content=body.model_dump())

    @app.get("/health", response_model=ApiResponse[HealthStatusData], tags=["Health"])
    def root_health(
        db: Session = Depends(get_db),
        cfg: Settings = Depends(get_settings),
    ) -> JSONResponse:
        """Top-level health endpoint for deployment platform probes."""
        return health_check(db=db, settings=cfg)

    app.include_router(api_router, prefix=settings.API_V1_PREFIX)
    return app


app = create_app()
