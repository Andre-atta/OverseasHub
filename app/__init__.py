from flask import Flask, render_template, redirect, url_for, flash
from flask_login import LoginManager, login_required, current_user
from config import Config
from app.models import db, User
from app.models import HostInstitution
import json
from flask import render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Effettua il login per accedere a questa pagina."
login_manager.login_message_category = "warning"

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)

    @app.after_request
    def add_header(response):
        if 'Cache-Control' not in response.headers:
            response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
            response.headers['Pragma'] = 'no-cache'
            response.headers['Expires'] = '-1'
        return response

    # ====================================================
    # REGISTRAZIONE BLUEPRINT
    # ====================================================
    from app.auth import auth_bp
    app.register_blueprint(auth_bp)

    from app.student import student_bp
    app.register_blueprint(student_bp)

    from app.admin import admin_bp
    app.register_blueprint(admin_bp) 

    from app.lecturer import lecturer_bp
    app.register_blueprint(lecturer_bp)

    from app.overseas_staff import staff_bp
    app.register_blueprint(staff_bp)
    
    # ====================================================
    # ROTTE PUBBLICHE GLOBALI
    # ====================================================
    @app.route("/")
    def index():
        # 1. Recupera solo gli istituti attivi e con le coordinate inserite
        institutions = HostInstitution.query.filter(
            HostInstitution.is_active == True,
            HostInstitution.latitude.isnot(None),
            HostInstitution.longitude.isnot(None)
        ).all()
        
        # 2. Crea il dizionario formattato per il Globo
        globe_data = [
            {
                "lat": float(inst.latitude),
                "lng": float(inst.longitude),
                "name": inst.institution_name,
                "logo": inst.university_logo,
                "icon": "fa-building-columns"
            }
            for inst in institutions
        ]
        
        # 3. Passa globe_data alla home page
        return render_template("index.html", globe_data=json.dumps(globe_data), institutions=institutions)

    @app.route("/terms")
    def terms():
        return render_template("terms.html")

    @app.route("/privacy")
    def privacy():
        return render_template("privacy.html")

    @app.route("/faq")
    def faq():
        return render_template("faq.html")

    @app.route("/guidelines")
    def guidelines():
        return render_template("guidelines.html")

    @app.route("/office")
    def office():
        return render_template("office.html")

    

    return app