# WHAT: Creates the shared tools (database, migrations, JWT, API docs) once.
# WHY:  create_app() connects them to the app; routes import them from here.

from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_smorest import Api, Blueprint
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
api = Api()

# our API answers bad input with 400 (flask-smorest's default is 422)
Blueprint.ARGUMENTS_PARSER.DEFAULT_VALIDATION_STATUS = 400
