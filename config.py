"""
=======================================================================
Application Configuration
=======================================================================

---------------------------------------
Module for loading environment variables and setting the global
Flask application configuration.

=======================================================================

"""

import os
from dotenv import load_dotenv

# Absolute path to the project root directory
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Load .env file before app instantiation
load_dotenv(os.path.join(BASE_DIR, '.env'))


class Config:
    """
    Configuration class containing operational parameters 
    for Flask, SQLAlchemy, and security policies.
    """
    
    # Security key for signing session cookies 
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-fallback-secret-key-change-me")

    # ==========================================
    # DATABASE CONFIGURATION
    # ==========================================
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME", "overseashub_db")
    
    # Database URI construction
    if DB_PASSWORD:
        SQLALCHEMY_DATABASE_URI = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    else:
        SQLALCHEMY_DATABASE_URI = f"postgresql://{DB_USER}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

    # Disable SQLAlchemy event tracking to save memory
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    
    # Limit maximum upload size (e.g., PDFs) to 16 Megabytes
    # Prevents memory overload or DoS attacks via large payloads
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024