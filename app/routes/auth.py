# WHAT: Register, log in (get a JWT token), and "who am I".
# WHY:  Every protected endpoint later needs to know who is calling and their role.

from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from flask_smorest import Blueprint
from sqlalchemy.exc import IntegrityError

from app.errors import error
from app.extensions import db
from app.models import User
from app.schemas import LoginSchema, RegisterSchema, TokenSchema, UserSchema

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth", description="Register, log in, who am I")


@auth_bp.post("/register")
@auth_bp.arguments(RegisterSchema)
@auth_bp.response(201, UserSchema)
def register(data):
    user = User(username=data["username"], role=data["role"])
    user.set_password(data["password"])
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error("username already taken", 409)
    return user


@auth_bp.post("/login")
@auth_bp.arguments(LoginSchema)
@auth_bp.response(200, TokenSchema)
def login(data):
    user = db.session.scalar(db.select(User).where(User.username == data["username"]))

    # same message for "no such user" and "wrong password", so attackers can't discover usernames
    if user is None or not user.check_password(data["password"]):
        return error("invalid username or password", 401)

    # identity = who this is (must be a string); the role travels inside the token
    token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    return {"access_token": token}


@auth_bp.get("/me")
@jwt_required()  # no valid token -> 401, and this function never runs
@auth_bp.response(200, UserSchema)
def me():
    return db.get_or_404(User, int(get_jwt_identity()), description="user not found")
