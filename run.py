"""
Punto di ingresso principale dell'applicazione.
Avvia il server WSGI di Flask.
"""
import os
from app import create_app, db

app = create_app()

# Crea le tabelle se non esistono. 
# NOTA: In produzione avanzata, rimuovere questa riga e usare Flask-Migrate.
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    # Legge la modalità debug dall'ambiente (di default attiva per lo sviluppo locale)
    debug_mode = os.getenv("FLASK_DEBUG", "True").lower() in ("true", "1", "t")
    
    # Assegna la porta dinamicamente (utile per i deploy cloud come Heroku/Render)
    port = int(os.getenv("PORT", 5000))
    
    # host="0.0.0.0" permette di esporre l'app sulla rete locale (es. test da smartphone)
    app.run(host="0.0.0.0", port=port, debug=debug_mode)