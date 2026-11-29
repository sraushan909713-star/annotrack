# WHAT: Endpoints to create, list, read, update and delete batches.
# WHY:  Batch is the main resource. Scenes belong to a batch.

from flask import request
from flask_jwt_extended import jwt_required
from flask_smorest import Blueprint
from sqlalchemy.exc import IntegrityError

from app.decorators import role_required
from app.errors import error
from app.extensions import db
from app.models import Batch
from app.schemas import BATCH_STATUSES, BatchSchema, BatchUpdateSchema

batches_bp = Blueprint("batches", __name__, url_prefix="/api/batches", description="Annotation batches")


@batches_bp.get("")
@jwt_required()
@batches_bp.response(200, BatchSchema(many=True))
def list_batches():
    query = db.select(Batch).order_by(Batch.id)
    status = request.args.get("status")
    if status:
        if status not in BATCH_STATUSES:
            return error(f"status must be one of {BATCH_STATUSES}", 400)
        query = query.where(Batch.status == status)
    return db.session.scalars(query).all()


@batches_bp.post("")
@role_required("reviewer")
@batches_bp.arguments(BatchSchema)  # checks the JSON body, then passes it in as `data`
@batches_bp.response(201, BatchSchema)  # turns the returned Batch into JSON
def create_batch(data):
    batch = Batch(**data)
    db.session.add(batch)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error(f"batch '{data['name']}' already exists", 409)
    return batch


@batches_bp.get("/<int:batch_id>")
@jwt_required()
@batches_bp.response(200, BatchSchema)
def get_batch(batch_id):
    return db.get_or_404(Batch, batch_id, description="batch not found")


@batches_bp.patch("/<int:batch_id>")
@role_required("reviewer")
@batches_bp.arguments(BatchUpdateSchema(partial=True))  # PATCH: every field optional
@batches_bp.response(200, BatchSchema)
def update_batch(data, batch_id):
    batch = db.get_or_404(Batch, batch_id, description="batch not found")
    for field, value in data.items():
        setattr(batch, field, value)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error("a batch with that name already exists", 409)
    return batch


@batches_bp.delete("/<int:batch_id>")
@role_required("reviewer")
@batches_bp.response(204)
def delete_batch(batch_id):
    batch = db.get_or_404(Batch, batch_id, description="batch not found")
    db.session.delete(batch)
    db.session.commit()
