from fastapi import APIRouter, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from backend.app.db.session import check_database_connection

router = APIRouter()


def get_health_status(status_label: str = "healthy") -> dict:
    """Execute a live database ping and return health status or raise 503."""
    try:
        check_database_connection()
        return {"status": status_label, "database": "connected"}
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database connection unavailable: {exc.__class__.__name__}",
        )


@router.get("")
def health_check():
    """Verify API and PostgreSQL database connectivity."""
    return get_health_status("healthy")
