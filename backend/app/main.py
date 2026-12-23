import logging

from fastapi import FastAPI

from app.api.health import router as health_router
from app.core.config import get_settings

settings = get_settings()

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Records, explains and audits decisions made by AI systems.",
)

app.include_router(health_router, prefix="/api/v1")

logger.info("%s started in %s mode", settings.app_name, settings.environment)