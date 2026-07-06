from flask_login import UserMixin
from app import db


class User(db.Model, UserMixin):
    __tablename__ = "utenti"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    cognome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)

    ruolo = db.Column(db.String(20), nullable=False)
    # valori possibili: studente, docente, ufficio

    def __repr__(self):
        return f"<User {self.email}>"