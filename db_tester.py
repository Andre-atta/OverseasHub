from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from config import Config  # Assicurati che il tuo file si chiami config.py

# Inizializziamo un'app Flask minimale
app = Flask(__name__)
app.config.from_object(Config)

# Inizializziamo SQLAlchemy
db = SQLAlchemy(app)

def test_connection():
    # Flask richiede un "contesto" per interagire con il database
    with app.app_context():
        try:
            # Chiediamo al database di restituirci un semplice "1"
            db.session.execute(text('SELECT 1'))
            print("✅ Connessione al database PostgreSQL stabilita con successo!")
        except Exception as e:
            print("❌ Errore di connessione. Dettagli:")
            print(e)

if __name__ == '__main__':
    test_connection()