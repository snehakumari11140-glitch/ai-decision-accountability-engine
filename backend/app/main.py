import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.audit import router as audit_router
from app.api.auth import router as auth_router
from app.api.checkpoints import router as checkpoints_router
from app.api.decisions import router as decisions_router
from app.api.evaluations import router as evaluations_router
from app.api.evidence import router as evidence_router
from app.api.explanations import router as explanations_router
from app.api.health import router as health_router
from app.api.model_versions import router as model_versions_router
from app.api.policies import router as policies_router
from app.api.reviews import router as reviews_router
from app.api.users import router as users_router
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


@app.exception_handler(RequestValidationError)
def handle_validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
    """Explain what was invalid without echoing submitted values such as passwords."""
    details = [{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in error.errors()]
    return JSONResponse(status_code=422, content={"detail": details})


app.include_router(health_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(model_versions_router, prefix="/api/v1")
app.include_router(decisions_router, prefix="/api/v1")
app.include_router(evidence_router, prefix="/api/v1")
app.include_router(policies_router, prefix="/api/v1")
app.include_router(evaluations_router, prefix="/api/v1")
app.include_router(reviews_router, prefix="/api/v1")
app.include_router(audit_router, prefix="/api/v1")
app.include_router(explanations_router, prefix="/api/v1")
app.include_router(checkpoints_router, prefix="/api/v1")

logger.info("%s started in %s mode", settings.app_name, settings.environment)