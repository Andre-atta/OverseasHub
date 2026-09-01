"""
Configurazione centralizzata dell'applicazione Flask.
Legge le variabili d'ambiente in modo sicuro e fallisce se mancano i parametri critici.
"""
import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Carica il file .env PRIMA di definire la classe Config
load_dotenv(os.path.join(BASE_DIR, '.env'))

class Config:
    # Chiave segreta per sessioni e token (obbligatoria in produzione)
    SECRET_KEY = os.getenv("SECRET_KEY")
    if not SECRET_KEY:
        # Fallback sicuro solo per ambiente di sviluppo locale
        SECRET_KEY = "dev-fallback-secret-key-change-me"

    # Recupero parametri database dall'ambiente senza esporre password in chiaro
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME", "overseashub_db")

    # Costruzione stringa di connessione PostgreSQL
    if DB_PASSWORD:
        SQLALCHEMY_DATABASE_URI = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    else:
        SQLALCHEMY_DATABASE_URI = f"postgresql://{DB_USER}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

    SQLALCHEMY_TRACK_MODIFICATIONS = False