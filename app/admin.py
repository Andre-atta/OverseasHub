# app/admin.py
from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy.exc import IntegrityError
from app.models import db, User, Student, Lecturer, OverseasStaff, HostInstitution, MobilityApplication, Document, MappedExam

admin_bp = Blueprint('admin', __name__, url_prefix='/admin_dashboard')

@admin_bp.route('/')
def view_db():
    users = User.query.all()
    students = Student.query.all()
    lecturers = Lecturer.query.all()
    staff = OverseasStaff.query.all()
    institutions = HostInstitution.query.all()
    applications = MobilityApplication.query.all()
    documents = Document.query.all()
    mapped_exams = MappedExam.query.all()

    return render_template(
        'db_admin.html',
        users=users,
        students=students,
        lecturers=lecturers,
        staff=staff,
        institutions=institutions,
        applications=applications,
        documents=documents,
        mapped_exams=mapped_exams
    )

@admin_bp.route('/delete/<string:table_name>/<int:record_id>', methods=['POST'])
def delete_record(table_name, record_id):
    try:
        # Mappatura completa di tutte le tabelle
        if table_name == 'User': record = User.query.get_or_404(record_id)
        elif table_name == 'Student': record = Student.query.get_or_404(record_id)
        elif table_name == 'Lecturer': record = Lecturer.query.get_or_404(record_id)
        elif table_name == 'OverseasStaff': record = OverseasStaff.query.get_or_404(record_id)
        elif table_name == 'HostInstitution': record = HostInstitution.query.get_or_404(record_id)
        elif table_name == 'MobilityApplication': record = MobilityApplication.query.get_or_404(record_id)
        elif table_name == 'MappedExam': record = MappedExam.query.get_or_404(record_id)
        elif table_name == 'Document': record = Document.query.get_or_404(record_id)
        else:
            flash(f"Tabella {table_name} non riconosciuta.", "danger")
            return redirect(url_for('admin.view_db'))

        db.session.delete(record)
        db.session.commit()
        flash(f"Record [ID: {record_id}] eliminato con successo dalla tabella {table_name}.", "success")

    except Exception as e:
        db.session.rollback()
        flash(f"Errore durante l'eliminazione (Violazione di vincoli/Foreign Key): {str(e)}", "danger")

    return redirect(url_for('admin.view_db'))


@admin_bp.route('/clear_table/<string:table_name>', methods=['POST'])
def clear_table(table_name):
    # Mappatura del nome della tabella alla classe del modello SQLAlchemy
    model_mapping = {
        'User': User,
        'Student': Student,
        'Lecturer': Lecturer,
        'OverseasStaff': OverseasStaff,
        'HostInstitution': HostInstitution,
        'MobilityApplication': MobilityApplication,
        'Document': Document,
        'MappedExam': MappedExam
    }

    ModelClass = model_mapping.get(table_name)
    if not ModelClass:
        flash("Tabella non valida.", "danger")
        return redirect(url_for('admin.view_db'))

    try:
        # Esegue una delete di massa (TRUNCATE logico)
        deleted_rows = db.session.query(ModelClass).delete()
        db.session.commit()
        flash(f"Tabella {table_name} svuotata con successo! Eliminati {deleted_rows} record.", "success")
        
    except IntegrityError:
        db.session.rollback()
        flash(f"Impossibile svuotare la tabella {table_name}. Elimina prima i record dalle tabelle dipendenti (Errore di vincolo Foreign Key).", "warning")
    except Exception as e:
        db.session.rollback()
        flash(f"Si è verificato un errore critico: {str(e)}", "danger")

    return redirect(url_for('admin.view_db'))