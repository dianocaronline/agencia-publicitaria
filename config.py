import os
from pathlib import Path
from dotenv import load_dotenv
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env')
def database_uri():
    uri = os.getenv('DATABASE_URL') or f"sqlite:///{BASE_DIR / 'instance' / 'evoluciono.db'}"
    for prefix in ('postgres://', 'postgresql://'):
        if uri.startswith(prefix):
            return 'postgresql+psycopg://' + uri[len(prefix):]
    return uri

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI = database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {'pool_pre_ping': True}
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = os.getenv('COOKIE_SECURE', os.getenv('RENDER','false')).lower() == 'true'
    MAX_CONTENT_LENGTH = 1024 * 1024
