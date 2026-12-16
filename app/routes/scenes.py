# WHAT: Endpoints to add scenes, list them, and get an S3 upload link for a scene.
# WHY:  Scenes are the actual work items, and each one belongs to a batch.

from uuid import uuid4

from flask import current_app, request
from flask_jwt_extended import jwt_required
from flask_smorest import Blueprint
from werkzeug.utils import secure_filename

from app.errors import error
from app.extensions import db
from app.models import Batch, Scene
from app.schemas import SCENE_STATUSES, SceneSchema, UploadRequestSchema, UploadUrlSchema
from app.storage import create_upload_url

scenes_bp = Blueprint("scenes", __name__, url_prefix="/api/batches", description="Scenes inside a batch")


@scenes_bp.post("/<int:batch_id>/scenes")
@jwt_required()
@scenes_bp.arguments(SceneSchema)
@scenes_bp.response(201, SceneSchema)
def create_scene(data, batch_id):
    batch = db.get_or_404(Batch, batch_id, description="batch not found")

    # business rule (stays in the route, because it depends on the batch's state)
    if batch.status == "done":
        return error("cannot add scenes to a batch that is done", 409)

    scene = Scene(batch_id=batch.id, **data)
    db.session.add(scene)
    db.session.commit()
    return scene


@scenes_bp.get("/<int:batch_id>/scenes")
@jwt_required()
@scenes_bp.response(200, SceneSchema(many=True))
def list_scenes(batch_id):
    db.get_or_404(Batch, batch_id, description="batch not found")
    query = db.select(Scene).where(Scene.batch_id == batch_id).order_by(Scene.id)
    status = request.args.get("status")
    if status:
        if status not in SCENE_STATUSES:
            return error(f"status must be one of {SCENE_STATUSES}", 400)
        query = query.where(Scene.status == status)
    return db.session.scalars(query).all()


@scenes_bp.post("/<int:batch_id>/scenes/<int:scene_id>/upload-url")
@jwt_required()
@scenes_bp.arguments(UploadRequestSchema)
@scenes_bp.response(200, UploadUrlSchema)
def create_scene_upload_url(data, batch_id, scene_id):
    # the scene must exist AND belong to this batch
    scene = db.session.scalar(
        db.select(Scene).where(Scene.id == scene_id, Scene.batch_id == batch_id)
    )
    if scene is None:
        return error("scene not found", 404)

    # secure_filename strips tricks like "../../"; uuid stops two uploads overwriting each other
    key = f"batches/{batch_id}/scenes/{scene_id}/{uuid4().hex}-{secure_filename(data['filename'])}"
    return {
        "upload_url": create_upload_url(key, data["content_type"]),
        "key": key,
        "expires_in": current_app.config["S3_UPLOAD_URL_EXPIRES"],
    }
