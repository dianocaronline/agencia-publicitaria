import os
from pathlib import Path
from dotenv import load_dotenv
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env')
class Config:
    SECRET_KEY = os.getenv('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI = (os.getenv('DATABASE_URL') or f"sqlite:///{BASE_DIR / 'instance' / 'evoluciono.db'}").replace('postgres://','postgresql://',1)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = os.getenv('COOKIE_SECURE', os.getenv('RENDER','false')).lower() == 'true'
    MAX_CONTENT_LENGTH = 1024 * 1024
