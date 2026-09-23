"""
=======================================================================
Application Factory
=======================================================================


---------------------------------
This module initializes the Flask application, 
configures core extensions (SQLAlchemy, Flask-Login), 
registers domain blueprints, and defines global public routes.

=======================================================================

"""

import json
from flask import Flask, render_template
from flask_login import LoginManager
from config import Config
from app.models import db, User, HostInstitution

# Initialize Flask-Login manager
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Effettua il login per accedere a questa pagina."
login_manager.login_message_category = "warning"

@login_manager.user_loader

def load_user(user_id):
    """
    Callback used by Flask-Login to reload the user object from the user ID
    stored in the session.
    """
    return User.query.get(int(user_id))

def create_app(config_class=Config):
    """
    Factory function to create and configure the Flask application instance.
    """
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions with the application instance
    db.init_app(app)
    login_manager.init_app(app)

    @app.after_request
    def add_header(response):
        """
        Security measure: Forces the browser to not cache HTTP responses.
        Prevents unauthorized access to sensitive pages via the browser's 
        'back' button after a user has logged out.
        """
        if 'Cache-Control' not in response.headers:
            response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
            response.headers['Pragma'] = 'no-cache'
            response.headers['Expires'] = '-1'
        return response

    # ====================================================
    # BLUEPRINTS REGISTRATION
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
    # GLOBAL PUBLIC ROUTES
    # ====================================================
    
    @app.route("/")
    def index():
        """
        Renders the landing page.
        Fetches active host institutions with valid geographic coordinates 
        to populate the interactive 3D globe visualization.
        """
        # Fetch only active institutions mapped with coordinates
        institutions = HostInstitution.query.filter(
            HostInstitution.is_active == True,
            HostInstitution.latitude.isnot(None),
            HostInstitution.longitude.isnot(None)
        ).all()
        
        # Construct the JSON dataset for the frontend globe renderer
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