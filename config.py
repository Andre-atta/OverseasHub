import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = "overseashub-secret-key"

    SQLALCHEMY_DATABASE_URI = "postgresql://postgres:<la_tua_password>@localhost:5432/<nome_db>"
    SQLALCHEMY_TRACK_MODIFICATIONS = False