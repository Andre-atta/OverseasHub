from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import Config

db = SQLAlchemy()
login_manager = LoginManager()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)

    login_manager.login_view = "login"

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from flask import render_template, request, redirect, url_for, flash
    from flask_login import login_user, logout_user, login_required, current_user
    from werkzeug.security import generate_password_hash, check_password_hash

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            nome = request.form.get("nome")
            cognome = request.form.get("cognome")
            email = request.form.get("email")
            password = request.form.get("password")
            conferma_password = request.form.get("conferma_password")
            ruolo = request.form.get("ruolo")

            if password != conferma_password:
                flash("Le password non coincidono.", "danger")
                return redirect(url_for("register"))

            utente_esistente = User.query.filter_by(email=email).first()
            if utente_esistente:
                flash("Email già registrata.", "danger")
                return redirect(url_for("register"))

            nuovo_utente = User(
                nome=nome,
                cognome=cognome,
                email=email,
                password=generate_password_hash(password),
                ruolo=ruolo
            )

            db.session.add(nuovo_utente)
            db.session.commit()

            flash("Registrazione completata. Ora puoi accedere.", "success")
            return redirect(url_for("login"))

        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            email = request.form.get("email")
            password = request.form.get("password")

            utente = User.query.filter_by(email=email).first()

            if not utente or not check_password_hash(utente.password, password):
                flash("Email o password non corretti.", "danger")
                return redirect(url_for("login"))

            login_user(utente)

            if utente.ruolo == "studente":
                return redirect(url_for("dashboard_studente"))
            elif utente.ruolo == "docente":
                return redirect(url_for("dashboard_docente"))
            elif utente.ruolo == "ufficio":
                return redirect(url_for("dashboard_ufficio"))

            return redirect(url_for("index"))

        return render_template("login.html")

    @app.route("/logout")
    @login_required
    def logout():
        logout_user()
        return redirect(url_for("index"))

    @app.route("/dashboard/studente")
    @login_required
    def dashboard_studente():
        return f"Ciao {current_user.nome}, questa sarà la dashboard Studente."

    @app.route("/dashboard/docente")
    @login_required
    def dashboard_docente():
        return f"Ciao {current_user.nome}, questa sarà la dashboard Docente."

    @app.route("/dashboard/ufficio")
    @login_required
    def dashboard_ufficio():
        return f"Ciao {current_user.nome}, questa sarà la dashboard Ufficio Overseas."

    # --- ROTTE PER TERMINI E PRIVACY ---
    @app.route("/terms")
    def terms():
        return render_template("terms.html")

    @app.route("/privacy")
    def privacy():
        return render_template("privacy.html")

    # --- ROTTE PER FAQ ---
    @app.route("/faq")
    def faq():
        return render_template("faq.html")
    # --- ROTTE PER GUIDELINES ---
    @app.route("/guidelines")
    def guidelines():
        return render_template("guidelines.html")
    # -- ROTTE PER OFFICE ---
    @app.route("/office")
    def office():
        return render_template("office.html")

    return app