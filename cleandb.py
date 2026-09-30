"""
=======================================================================
Database Wipe Script
=======================================================================

----------------------------------
Executes a complete and irreversible deletion of all database records.
Requires a 3-step validation process (including a specific passphrase) 
to prevent accidental data loss in production environments.

=======================================================================

"""

import sys
from app import create_app
from app.models import (
    db, User, Student, Lecturer, OverseasStaff,
    HostInstitution, MobilityApplication, Document, MappedExam
)

def wipe_database():
    """
    Handles the validation and execution of the database delete operation.
    Enforces a strict dependency-ordered deletion to prevent Foreign Key violations.
    """
    print("\n" + "=" * 60)
    print("[WARNING] DATABASE WIPE INITIALIZED")
    print("=" * 60)
    print("You are about to permanently delete all records in the database.")
    print("Users, applications, documents, and institutions will be lost.\n")
    
    # Step 1: Security Passphrase
    check1 = input("1. Enter security passphrase ('basididati2026') to proceed: ")
    if check1 != "basididati2026":
        print("[ABORTED] Invalid passphrase. Database remains unmodified.")
        sys.exit(0)
        
    # Step 2: First Confirmation
    check2 = input("2. Are you certain you wish to drop all records? (y/n): ")
    if check2.strip().lower() != 'y':
        print("[ABORTED] Operation cancelled. Database remains unmodified.")
        sys.exit(0)
        
    # Step 3: Final Confirmation
    check3 = input("3. Final confirmation. This action is irreversible. Proceed? (y/n): ")
    if check3.strip().lower() != 'y':
        print("[ABORTED] Operation cancelled. Database remains unmodified.")
        sys.exit(0)
        
    print("\nExecuting database wipe...")
    
    app = create_app()
    with app.app_context():
        try:
            # Dependency-ordered deletion (Children before Parents) to respect Foreign Keys
            MappedExam.query.delete()
            Document.query.delete()
            MobilityApplication.query.delete()
            HostInstitution.query.delete()
            Student.query.delete()
            Lecturer.query.delete()
            OverseasStaff.query.delete()
            User.query.delete()
            
            db.session.commit()
            print("[SUCCESS] All tables have been successfully cleared.")
        
        except Exception as e:
            db.session.rollback()
            print(f"\n[ERROR] A critical error occurred during the wipe process: {str(e)}")
            print("Transaction rolled back to preserve database integrity.")
            sys.exit(1)


if __name__ == '__main__':
    wipe_database()