from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.config import settings
from backend.app.api.routers import api_router
from backend.app.api.routers.health import get_health_status

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url="/api/v1/openapi.json"
)

# Set all CORS enabled origins
has_explicit_origins = bool(settings.CORS_ORIGINS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[str(origin) for origin in settings.CORS_ORIGINS] if has_explicit_origins else ["*"],
    allow_credentials=has_explicit_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")

@app.get("/health")
def root_health_check():
    """Render health check endpoint verifying PostgreSQL connectivity."""
    return get_health_status("ok")
