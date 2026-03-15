"""Health check endpoint."""

from fastapi import APIRouter, Depends

from app.config import Settings, get_settings

router = APIRouter(tags=["health"])


@router.get("/health", summary="Health check")
async def health_check(settings: Settings = Depends(get_settings)) -> dict:
    """Return the service health status and configured model name.

    Args:
        settings: Injected application settings.

    Returns:
        A dict with ``status`` and ``model`` fields.
    """
    return {"status": "healthy", "model": settings.model_name}
