"""
=======================================================================
Main Application Entry Point
=======================================================================

------------------------------------------
This script serves as the WSGI entry point for the Flask application.
It initializes the application factory, ensures the database schema is 
created, and binds the server to the configured host and port.

=======================================================================

"""

import os
from app import create_app, db

# Instantiate the Flask application via the factory pattern
app = create_app()

# Initialize database schema automatically (Development & initial setup)
# Note: For advanced production workflows, this should be handled via Flask-Migrate
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    # Determine debug mode from environment variables (Default: True for local dev)
    debug_mode = os.getenv("FLASK_DEBUG", "True").lower() in ("true", "1", "t")
    
    # Dynamically allocate port (Required for Docker and cloud PaaS like Render/Heroku)
    port = int(os.getenv("PORT", 5000))
    
    # Bind to 0.0.0.0 to expose the app to the local network or Docker container interface
    app.run(host="0.0.0.0", port=port, debug=debug_mode)