"""
=======================================================================
Database Connection Tester (Enhanced)
=======================================================================
----------------------------------------

Diagnostic script to verify the connection to the PostgreSQL database 
and ensure that ALL defined ORM models are correctly mapped to existing 
tables. This script is strictly read-only and does not modify any data.
======================================================================= 
"""

import sys
from sqlalchemy import text, inspect
from sqlalchemy.exc import SQLAlchemyError

from app import create_app
from app.models import db

def test_connection():
    """
    Attempts to connect to the database and retrieve table metadata.
    Compares existing tables against the ORM MetaData registry.
    Exits with code 0 ONLY if all expected tables are found.
    """
    app = create_app()

    with app.app_context():
        print("Testing database connection and schema mapping...\n")
        
        try:
            # 1. Test basic connectivity (Ping)
            db.session.execute(text('SELECT 1'))
            print("[\u2713] Database connection established successfully.")

            # 2. Retrieve tables from the actual Database (Physical Schema)
            inspector = inspect(db.engine)
            db_tables = set(inspector.get_table_names())
            
            # 3. Retrieve expected tables from SQLAlchemy Models (Logical Schema)
            # db.metadata.tables.keys() restituisce i nomi delle tabelle definiti 
            # nei tuoi file models.py (es. 'users', 'students', ecc.)
            expected_tables = set(db.metadata.tables.keys())
            
            if not expected_tables:
                print("[!] CRITICAL: No ORM models found in the application registry.")
                sys.exit(1)

            # 4. Confronto: Verifica che TUTTE le tabelle attese esistano nel DB
            missing_tables = expected_tables - db_tables
            
            if missing_tables:
                print(f"\n[X] FAILURE: Found {len(db_tables)} tables, but {len(missing_tables)} are MISSING from the database:")
                for table in missing_tables:
                    print(f"   - {table} (Missing)")
                print("\n[!] Please run 'python run.py' or 'python heavy_seed.py' to generate the schema.")
                sys.exit(1)
            else:
                print(f"[\u2713] Schema verification passed! All {len(expected_tables)} required tables are present:")
                for table in sorted(expected_tables):
                    print(f"   - {table}")
                print("\nSystem is fully ready for operations.")
                sys.exit(0)

        except SQLAlchemyError as e:
            print("\n[X] CRITICAL DATABASE ERROR: Connection failed.")
            print(f"Details: {str(e)}\n")
            print("Check your .env configuration (DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, DB_NAME).")
            sys.exit(1)

if __name__ == '__main__':
    test_connection()