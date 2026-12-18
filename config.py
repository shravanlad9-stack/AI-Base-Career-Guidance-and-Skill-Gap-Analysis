import os
from dotenv import load_dotenv

# Load environment variables from .env file if present
basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))

class Config:
    """Application configuration loaded from environment variables."""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-fallback-key-ai-career-guidance-2026'

    # Database Configuration (supports both DB_* and DATABASE_* env variables)
    DB_HOST = os.environ.get('DB_HOST') or os.environ.get('DATABASE_HOST') or 'localhost'
    DB_PORT = int(os.environ.get('DB_PORT') or os.environ.get('DATABASE_PORT') or 3306)
    DB_USER = os.environ.get('DB_USER') or os.environ.get('DATABASE_USER') or 'root'
    DB_PASSWORD = os.environ.get('DB_PASSWORD') if 'DB_PASSWORD' in os.environ else (os.environ.get('DATABASE_PASSWORD') or '')
    DB_NAME = os.environ.get('DB_NAME') or os.environ.get('DATABASE_NAME') or 'career_guidance_db'

    # File Upload Configuration
    UPLOAD_FOLDER = os.path.join(basedir, os.environ.get('UPLOAD_FOLDER') or 'uploads')
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH') or 16 * 1024 * 1024)  # 16 MB limit
    ALLOWED_EXTENSIONS = {'pdf', 'docx'}

    # Flask behavior
    DEBUG = os.environ.get('FLASK_DEBUG', '1') == '1'
    TEMPLATES_AUTO_RELOAD = True