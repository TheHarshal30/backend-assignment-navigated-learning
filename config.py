import os
from datetime import timedelta


class Config:
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "mysql+pymysql://gooru:gooru@localhost:3306/gooru",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "change-me-in-prod")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=12)

    PROFICIENCY_THRESHOLD = float(os.environ.get("PROFICIENCY_THRESHOLD", "0.7"))
    DIVERSITY_DOMINANCE_THRESHOLD = float(
        os.environ.get("DIVERSITY_DOMINANCE_THRESHOLD", "0.7")
    )
