import os
from dotenv import load_dotenv
from datetime import timedelta

load_dotenv() # reads .env and puts the values in environment variables

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-fallback")  # Default value for development
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///annotrack.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # key used to sign tokens; anyone who has it can create valid tokens
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-jwt-fallback")
    # tokens stop working after 1 hour, which limits damage if one is stolen
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    # Swagger / OpenAPI docs, served at /docs
    API_TITLE = "AnnoTrack API"
    API_VERSION = "v1"
    OPENAPI_VERSION = "3.0.3"
    OPENAPI_URL_PREFIX = "/"
    OPENAPI_SWAGGER_UI_PATH = "/docs"
    OPENAPI_SWAGGER_UI_URL = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.17.14/"
    # adds the "Authorize" button so you can paste a JWT in the docs
    API_SPEC_OPTIONS = {
        "components": {"securitySchemes": {"bearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}}},
        "security": [{"bearerAuth": []}],
    }

class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"  # In-memory database for testing
    JWT_SECRET_KEY = "test-only-secret-key-at-least-32-bytes-long"
