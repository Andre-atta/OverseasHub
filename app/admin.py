"""
=======================================================================
Database Administration Blueprint (Testing & Debugging Utility)
=======================================================================

---------------------------------------------
Provides a direct web interface for database management and debugging.
Allows for granular record deletion and bulk table truncation.

DESIGN CHOICE JUSTIFICATION:
This internal module was intentionally designed and implemented to 
accelerate the testing phase. It provides developers with an immediate, 
integrated visual feedback loop of the database state, avoiding the 
friction of continuously querying PostgreSQL via external CLI or GUI 
tools (like pgAdmin 4) during rapid prototyping and CRUD validations.

WARNING: This module grants direct CRUD access to the underlying tables.
In a true production environment, these routes must be strictly protected 
by high-level RBAC (Role-Based Access Control) decorators to prevent 
unauthorized data manipulation.

=======================================================================

"""

from flask import Blueprint, render_template, redirect, url_for, flash
from sqlalchemy.exc import IntegrityError
from app.models import (
    db, User, Student, Lecturer, OverseasStaff, 
    HostInstitution, MobilityApplication, Document, MappedExam
)

admin_bp = Blueprint('admin', __name__, url_prefix='/admin_dashboard')

# Centralized model registry for dynamic querying and operation mapping.
MODEL_REGISTRY = {
    'User': User,
    'Student': Student,
    'Lecturer': Lecturer,
    'OverseasStaff': OverseasStaff,
    'HostInstitution': HostInstitution,
    'MobilityApplication': MobilityApplication,
    'Document': Document,
    'MappedExam': MappedExam
}


@admin_bp.route('/')
def view_db():
    """
    Renders the comprehensive database dashboard.
    Fetches and displays all records from all registered tables simultaneously.
    """
    return render_template(
        'db_admin.html',
        users=User.query.all(),
        students=Student.query.all(),
        lecturers=Lecturer.query.all(),
        staff=OverseasStaff.query.all(),
        institutions=HostInstitution.query.all(),
        applications=MobilityApplication.query.all(),
        documents=Document.query.all(),
        mapped_exams=MappedExam.query.all()
    )


@admin_bp.route('/delete/<string:table_name>/<int:record_id>', methods=['POST'])
def delete_record(table_name, record_id):
    """
    Dynamically deletes a single record based on table name and primary key.
    Catches and flashes Foreign Key constraint violations to the UI.
    """
    ModelClass = MODEL_REGISTRY.get(table_name)
    
    if not ModelClass:
        flash(f"Invalid table name provided: {table_name}.", "danger")
        return redirect(url_for('admin.view_db'))

    try:
        record = ModelClass.query.get_or_404(record_id)
        db.session.delete(record)
        db.session.commit()
        flash(f"Record [ID: {record_id}] successfully deleted from {table_name}.", "success")
        
    except Exception as e:
        db.session.rollback()
        flash(f"Deletion failed (Foreign Key / Constraint Violation): {str(e)}", "danger")

    return redirect(url_for('admin.view_db'))


@admin_bp.route('/clear_table/<string:table_name>', methods=['POST'])
def clear_table(table_name):
    """
    Executes a bulk delete (logical TRUNCATE) on a specific table.
    Rejects the operation if dependent child records exist, enforcing DB integrity.
    """
    ModelClass = MODEL_REGISTRY.get(table_name)
    
    if not ModelClass:
        flash("Invalid table requested for clearing.", "danger")
        return redirect(url_for('admin.view_db'))

    try:
        # Executes a bulk delete operation natively through SQLAlchemy
        deleted_rows = db.session.query(ModelClass).delete()
        db.session.commit()
        flash(f"Table {table_name} successfully cleared! {deleted_rows} records removed.", "success")
        
    except IntegrityError:
        db.session.rollback()
        flash(f"Cannot clear {table_name}. Delete records from dependent child tables first (Foreign Key constraint limit).", "warning")
    except Exception as e:
        db.session.rollback()
        flash(f"A critical error occurred: {str(e)}", "danger")

    return redirect(url_for('admin.view_db'))