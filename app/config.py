"""Environment configuration; choose a database engine before adding a driver."""

import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    DATABASE_URL = os.environ.get("DATABASE_URL")
