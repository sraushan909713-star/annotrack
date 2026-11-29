# WHAT: A simple /health endpoint that returns {"status": "ok"}.
# WHY:  Docker, AWS and monitoring tools call it to check the app is running.

from flask_smorest import Blueprint

health_bp = Blueprint("health", __name__, description="Is the app running?")


@health_bp.get("/health")
@health_bp.response(200)
def health():
    return {"status": "ok"}
