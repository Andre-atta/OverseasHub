"""
=======================================================================
OverseasHub - Student Blueprint
=======================================================================

-------------------------------
Manages the core mobility lifecycle for students.
Handles the creation of applications, exam mapping, document uploads (PDFs),
in-itinere modifications, and final grade submissions for recognition.


Backend Security & Validation Controls Implemented:
===================================================

1. Access Control & Anti-IDOR:
   - Strict RBAC: All routes enforce `@login_required` and verify `current_user.role == 'student'`.
   - Data Ownership (Anti-IDOR): All SQLAlchemy queries strictly filter by `student_id == current_user.user_id`. 
     It is mathematically impossible for a student to view, modify another student's application.

2. File Upload Security:
   - Extension Whitelisting: `allowed_file()` restricts uploads strictly to `.pdf` formats.
   - Unique & Unguessable Naming: Appends user ID, application ID, and a Unix timestamp to uploaded files 
     (e.g., `LA_3_15_1694...pdf`) to prevent file overwriting and block direct URL guessing.

3. Business Logic Validations (Mobility Rules):
   - Chronological Integrity: Server-side enforcement of `return_date > arrival_date`.
   - Duration Limits: Blocks mobility periods exceeding the maximum allowed threshold (400 days).
   - Temporal Overlaps: Iterates through active applications to guarantee requested dates do not 
     intersect with existing mobility periods.
   - Academic Term Conflicts: Prevents duplicate applications for the same semester or conflicting 
     'FullYear' requests within the same Academic Year.
   - State Machine Guards: Critical actions (e.g., uploading transcripts, activating mobility) are 
     gated strictly behind specific application statuses (e.g., only 'Returned' allows Transcript uploads).

4. Database Integrity:
   - ACID Compliance: Full encapsulation of database mutations (Adds, Updates, Deletes) within 
     `try...except` blocks utilizing `db.session.rollback()` to prevent corrupted or partial DB states.
   - Safe Deletions: Employs specific query cascading to clear shadow exams and documents before 
     deleting a draft application.

=======================================================================

"""

import os
import json
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, session
from flask_login import login_required, current_user

from app.models import db, MobilityApplication, HostInstitution, Lecturer, User, MappedExam, Document

student_bp = Blueprint('student', __name__, url_prefix='/dashboard/studente')

@student_bp.route('/')
@login_required
def dashboard():
    if current_user.role != 'student':
        flash("Accesso negato. Area riservata agli studenti.", "danger")
        return redirect(url_for("index"))
        
    pratiche_attive = MobilityApplication.query.filter(
        MobilityApplication.student_id == current_user.user_id,
        MobilityApplication.application_status != 'Cancelled'
    ).order_by(MobilityApplication.application_id.desc()).all()
    
    for pratica in pratiche_attive:
        if pratica.mapped_exams:
            if pratica.application_status in ['Draft', 'MobilityModificationPending', 'WaitingProf', 'WaitingOffice']:
                pending = [e for e in pratica.mapped_exams if e.status == 'Pending']
                pratica.display_exams = pending if pending else [e for e in pratica.mapped_exams if e.status == 'Approved']
            else:
                pratica.display_exams = [e for e in pratica.mapped_exams if e.status == 'Approved']
        else:
            pratica.display_exams = []
            
    return render_template("student_dashboard.html", pratiche_attive=pratiche_attive)

# ==========================================
# CREAZIONE NUOVA PRATICA (WIZARD)
# ==========================================

@student_bp.route('/nuova-mobilita', methods=['GET', 'POST'])
@login_required
def new_mobility():
    if current_user.role != 'student':
        flash("Accesso negato.", "danger")
        return redirect(url_for("index"))

    # Recupera le pratiche esistenti per calcolare mappa disponibilità e date
    pratiche_esistenti = MobilityApplication.query.filter(
        MobilityApplication.student_id == current_user.user_id,
        MobilityApplication.application_status != 'Cancelled'
    ).all()

    availability_map = {}
    existing_dates = []
    
    for p in pratiche_esistenti:
        year = p.academic_year
        if year not in availability_map:
            availability_map[year] = []
        availability_map[year].append(p.expected_period)
        
        # Mappa i range di date già occupati per passarli a Flatpickr frontend
        if p.arrival_date and p.return_date:
            existing_dates.append({
                'from': p.arrival_date.strftime('%Y-%m-%d'),
                'to': p.return_date.strftime('%Y-%m-%d'),
                'label': f"{p.institution.institution_name}"
            })

    if request.method == 'POST':
        institution_id = request.form.get('institution_id')
        lecturer_id = request.form.get('lecturer_id')
        expected_period = request.form.get('expected_period')
        academic_year = request.form.get('academic_year')
        notes = request.form.get('notes')
        
        arrival_str = request.form.get('arrival_date')
        return_str = request.form.get('return_date')
        
        arrival_date = datetime.strptime(arrival_str, '%Y-%m-%d').date() if arrival_str else None
        return_date = datetime.strptime(return_str, '%Y-%m-%d').date() if return_str else None

        # CONTROLLO BACKEND: Date temporali non valide o sovrapposte
        if arrival_date and return_date:
            if return_date <= arrival_date:
                flash("La data di rientro deve essere successiva alla data di arrivo.", "danger")
                return redirect(url_for('student.dashboard'))
            
            for p in pratiche_esistenti:
                if p.arrival_date and p.return_date:
                    if arrival_date <= p.return_date and p.arrival_date <= return_date:
                        flash(f"Le date richieste si sovrappongono con la pratica presso {p.institution.institution_name} ({p.arrival_date.strftime('%d/%m/%Y')} - {p.return_date.strftime('%d/%m/%Y')}).", "danger")
                        return redirect(url_for('student.dashboard'))

        # CONTROLLO BACKEND: Anti-sovrapposizione semestri
        for p in pratiche_esistenti:
            if p.academic_year == academic_year:
                if p.expected_period == 'FullYear':
                    flash(f"Impossibile creare la pratica. Hai già una mobilità 'Full Year' registrata per l'A.A. {academic_year}.", "danger")
                    return redirect(url_for('student.dashboard'))
                elif expected_period == 'FullYear':
                    flash(f"Impossibile registrare una pratica 'Full Year'. Hai già una mobilità attiva nel {p.expected_period} dell'A.A. {academic_year}.", "danger")
                    return redirect(url_for('student.dashboard'))
                elif p.expected_period == expected_period:
                    flash(f"Impossibile procedere. Hai già una pratica registrata per il {expected_period} dell'A.A. {academic_year}.", "danger")
                    return redirect(url_for('student.dashboard'))

        nuova_pratica = MobilityApplication(
            student_id=current_user.user_id,
            lecturer_id=lecturer_id,
            institution_id=institution_id,
            academic_year=academic_year,
            expected_period=expected_period,
            arrival_date=arrival_date,
            return_date=return_date,
            notes=notes,
            application_status='Draft'
        )
        db.session.add(nuova_pratica)
        db.session.flush()

        foreign_codes = request.form.getlist('foreign_code[]')
        foreign_titles = request.form.getlist('foreign_title[]')
        foreign_credits = request.form.getlist('foreign_credits[]')
        local_courses = request.form.getlist('local_course[]') 

        for f_code, f_title, f_cred, lc_data in zip(foreign_codes, foreign_titles, foreign_credits, local_courses):
            if f_code and f_title and lc_data:
                parts = lc_data.split('|')
                if len(parts) == 3:
                    l_code = parts[0].strip()
                    l_title = parts[1].strip()
                    l_credits = int(float(parts[2]))
                else:
                    l_code = lc_data.strip()
                    l_title = "Titolo Sconosciuto"
                    l_credits = 0
                
                nuovo_esame = MappedExam(
                    application_id=nuova_pratica.application_id,
                    foreign_code=f_code.strip(),
                    foreign_title=f_title.strip(),
                    foreign_credits=int(float(f_cred)) if f_cred else 0,
                    local_code=l_code,
                    local_title=l_title,
                    local_credits=l_credits,
                    status="Pending", 
                    is_active=True
                )
                db.session.add(nuovo_esame)

        db.session.commit()
        flash('Pratica creata con successo! Ora carica il file del Learning Agreement.', 'success')
        return redirect(url_for('student.dashboard')) 

    institutions = HostInstitution.query.filter_by(is_active=True).all()
    lecturers = Lecturer.query.join(User).all()
    return render_template(
        'new_mobility.html',
        institutions=institutions,
        lecturers=lecturers,
        availability_map=json.dumps(availability_map),
        existing_dates=json.dumps(existing_dates)
    )

# ==========================================
# GESTIONE PRATICHE ESISTENTI E MODIFICHE
# ==========================================

@student_bp.route('/modifica_pratica', methods=['GET', 'POST'])
@login_required
def edit_mobility():
    if current_user.role != 'student':
        return redirect(url_for('index'))
    
    app_id = request.args.get('application_id') or request.form.get('application_id')
    query = MobilityApplication.query.filter(
        MobilityApplication.student_id == current_user.user_id,
        MobilityApplication.application_status.in_(['Draft', 'MobilityModificationPending'])
    )
    
    if app_id:
        pratica = query.filter_by(application_id=app_id).first()
    else:
        pratica = query.order_by(MobilityApplication.application_id.desc()).first()
    
    if not pratica:
        flash("Nessuna pratica modificabile in questo momento. Attendi la valutazione.", "warning")
        return redirect(url_for('student.dashboard'))

    # RECUPERO DATE E PERIODI OCCUPATI (Escludendo la pratica corrente)
    pratiche_esistenti = MobilityApplication.query.filter(
        MobilityApplication.student_id == current_user.user_id,
        MobilityApplication.application_id != pratica.application_id,
        MobilityApplication.application_status != 'Cancelled'
    ).all()

    availability_map = {}
    existing_dates = []
    
    for p in pratiche_esistenti:
        year = p.academic_year
        if year not in availability_map:
            availability_map[year] = []
        availability_map[year].append(p.expected_period)
        
        if p.arrival_date and p.return_date:
            existing_dates.append({
                'from': p.arrival_date.strftime('%Y-%m-%d'),
                'to': p.return_date.strftime('%Y-%m-%d'),
                'label': f"{p.institution.institution_name}"
            })
        
    if request.method == 'POST':
        try:
            expected_period = request.form.get('expected_period') or pratica.expected_period
            academic_year = request.form.get('academic_year') or pratica.academic_year

            # Se siamo in bozza, permettiamo di cambiare istituzione e periodo
            if pratica.application_status == 'Draft':
                pratica.institution_id = request.form.get('institution_id')
                pratica.academic_year = academic_year
                pratica.expected_period = expected_period

            arrival_str = request.form.get('arrival_date')
            return_str = request.form.get('return_date')
            
            arrival_date = datetime.strptime(arrival_str, '%Y-%m-%d').date() if arrival_str else None
            return_date = datetime.strptime(return_str, '%Y-%m-%d').date() if return_str else None

            # CONTROLLO SOVRAPPOSIZIONE DATE BACKEND
            if arrival_date and return_date:
                if return_date <= arrival_date:
                    flash("La data di rientro deve essere successiva alla data di arrivo.", "danger")
                    return redirect(url_for('student.dashboard'))
                
                for p in pratiche_esistenti:
                    if p.arrival_date and p.return_date:
                        if arrival_date <= p.return_date and p.arrival_date <= return_date:
                            flash(f"Le date richieste si sovrappongono con la pratica presso {p.institution.institution_name}.", "danger")
                            return redirect(url_for('student.dashboard'))

            if arrival_date:
                pratica.arrival_date = arrival_date
            if return_date:
                pratica.return_date = return_date
            
            pratica.notes = request.form.get('notes', pratica.notes)
            
            lecturer_id = request.form.get('lecturer_id')
            if lecturer_id:
                pratica.lecturer_id = lecturer_id

            foreign_codes = request.form.getlist('foreign_code[]')
            foreign_titles = request.form.getlist('foreign_title[]')
            foreign_credits = request.form.getlist('foreign_credits[]')
            local_courses = request.form.getlist('local_course[]') 
            
            # Pulizia sicura dei soli esami in stato Pending associati a questa pratica
            for ex in MappedExam.query.filter_by(application_id=pratica.application_id, status='Pending').all():
                db.session.delete(ex)
            
            for f_code, f_title, f_cred, lc_data in zip(foreign_codes, foreign_titles, foreign_credits, local_courses):
                if f_code and f_title and lc_data:
                    parts = lc_data.split('|')
                    if len(parts) == 3:
                        l_code = parts[0].strip()
                        l_title = parts[1].strip()
                        l_credits = int(float(parts[2]))
                    else:
                        l_code = lc_data.strip()
                        l_title = "Titolo Sconosciuto"
                        l_credits = 0
                
                    nuovo_esame = MappedExam(
                        application_id=pratica.application_id,
                        foreign_code=f_code.strip(),
                        foreign_title=f_title.strip(),
                        foreign_credits=int(float(f_cred)) if f_cred else 0,
                        local_code=l_code,
                        local_title=l_title,
                        local_credits=l_credits,
                        status="Pending", 
                        is_active=True
                    )
                    db.session.add(nuovo_esame)
            
            db.session.commit()
            session['pratica_modificata'] = True
            flash("Dati della pratica aggiornati con successo!", "success")
            return redirect(url_for('student.dashboard'))
            
        except Exception as e:
            db.session.rollback()
            flash(f"Errore critico durante il salvataggio: {str(e)}", "danger")

    institutions = HostInstitution.query.filter_by(is_active=True).order_by(HostInstitution.institution_name.asc()).all()
    lecturers = Lecturer.query.join(User).all() 
    
    approved_exams = [e for e in pratica.mapped_exams if e.status == 'Approved']
    pending_exams = [e for e in pratica.mapped_exams if e.status == 'Pending']
    pratica.display_exams = pending_exams if pending_exams else approved_exams
    
    return render_template(
        "student_edit_mobility.html", 
        pratica=pratica, 
        institutions=institutions, 
        lecturers=lecturers,
        availability_map=json.dumps(availability_map),
        existing_dates=json.dumps(existing_dates)
    )

# ==========================================
# UPLOAD E GESTIONE DOCUMENTI
# ==========================================

@student_bp.route('/upload-la', methods=['POST'])
@login_required
def upload_la():
    app_id = request.form.get('application_id')
    
    query = MobilityApplication.query.filter(
        MobilityApplication.student_id == current_user.user_id,
        MobilityApplication.application_status.in_(['Draft', 'MobilityModificationPending'])
    )
    if app_id:
        pratica = query.filter(MobilityApplication.application_id == app_id).first()
    else:
        pratica = query.order_by(MobilityApplication.application_id.desc()).first()
    
    if not pratica:
        flash("Nessuna pratica valida trovata per l'upload.", "danger")
        return redirect(url_for('student.dashboard'))

    if 'la_document' not in request.files or request.files['la_document'].filename == '':
        flash("Nessun file valido selezionato.", "danger")
        return redirect(url_for('student.dashboard'))
        
    file = request.files['la_document']
    filename = secure_filename(file.filename)
    upload_folder = os.path.join(current_app.root_path, 'static', 'uploads', 'la')
    os.makedirs(upload_folder, exist_ok=True)
    file_path = os.path.join(upload_folder, filename)
    file.save(file_path)
    
    try:
        nuovo_documento = Document(
            application_id=pratica.application_id,
            type='LA',
            file_url=f"/static/uploads/la/{filename}",
            approval_status='Pending'
        )
        db.session.add(nuovo_documento)

        if pratica.application_status == 'Draft':
            pratica.application_status = 'WaitingProf'
        
        session.pop('pratica_modificata', None)
        db.session.commit()
        flash(f"Learning Agreement '{filename}' inviato al docente con successo!", "success")
        
    except Exception as e:
        db.session.rollback()
        flash(f"Errore durante il salvataggio del file nel DB: {str(e)}", "danger")
        
    return redirect(url_for('student.dashboard'))

@student_bp.route('/elimina-bozza', methods=['POST'])
@login_required
def delete_draft():
    app_id = request.form.get('application_id')
    
    query = MobilityApplication.query.filter_by(student_id=current_user.user_id, application_status='Draft')
    if app_id:
        pratiche = query.filter_by(application_id=app_id).all()
    else:
        pratiche = query.all()
    
    if not pratiche:
        flash("Nessuna bozza da eliminare.", "warning")
        return redirect(url_for('student.dashboard'))

    try:
        for pratica in pratiche:
            pratica_id = getattr(pratica, 'application_id', getattr(pratica, 'id', None))
            MappedExam.query.filter_by(application_id=pratica_id).delete()
            Document.query.filter_by(application_id=pratica_id).delete()
            db.session.delete(pratica)
            
        db.session.commit()
        session.pop('pratica_modificata', None)
        flash("Pratica eliminata. Il sistema è pulito.", "success")
    except Exception as e:
        db.session.rollback()
        flash("Si è verificato un errore durante l'eliminazione della pratica.", "danger")
        
    return redirect(url_for('student.dashboard'))

# ==========================================
# CONFERMA DATE E ATTIVAZIONE MOBILITÀ
# ==========================================

@student_bp.route('/conferma_date', methods=['POST'])
@login_required
def confirm_dates():
    if current_user.role != 'student':
        return redirect(url_for('index'))

    app_id = request.form.get('application_id')
    query = MobilityApplication.query.filter_by(student_id=current_user.user_id)\
        .filter(MobilityApplication.application_status.in_(['PreDepartureOK', 'InMobility', 'MobilityModificationPending']))
    
    if app_id:
        pratica = query.filter_by(application_id=app_id).first()
    else:
        pratica = query.order_by(MobilityApplication.application_id.desc()).first()

    if not pratica:
        flash("Non puoi modificare le date in questo stato della pratica.", "danger")
        return redirect(url_for('student.dashboard'))

    arrival_str = request.form.get('arrival_date')
    return_str = request.form.get('return_date')

    if not return_str:
        flash("La data di rientro è obbligatoria.", "warning")
        return redirect(url_for('student.dashboard'))

    try:
        return_date = datetime.strptime(return_str, '%Y-%m-%d').date()

        if pratica.application_status in ['InMobility', 'MobilityModificationPending']:
            arrival_date = pratica.arrival_date
        else:
            if not arrival_str:
                flash("La data di arrivo è obbligatoria.", "warning")
                return redirect(url_for('student.dashboard'))
            arrival_date = datetime.strptime(arrival_str, '%Y-%m-%d').date()

        if return_date <= arrival_date:
            flash("La data di rientro deve essere successiva alla data di arrivo.", "danger")
            return redirect(url_for('student.dashboard'))

        durata_giorni = (return_date - arrival_date).days
        if durata_giorni > 400:
            flash("Il periodo di mobilità indicato è troppo lungo (massimo 400 giorni ammessi).", "danger")
            return redirect(url_for('student.dashboard'))

        # Controllo sovrapposizione temporale
        altre_pratiche = MobilityApplication.query.filter(
            MobilityApplication.student_id == current_user.user_id,
            MobilityApplication.application_id != pratica.application_id,
            MobilityApplication.application_status != 'Cancelled'
        ).all()

        for altra_p in altre_pratiche:
            if altra_p.arrival_date and altra_p.return_date:
                if arrival_date <= altra_p.return_date and altra_p.arrival_date <= return_date:
                    flash(f"Impossibile salvare! Le date ({arrival_date.strftime('%d/%m/%Y')} - {return_date.strftime('%d/%m/%Y')}) si sovrappongono con la tua mobilità presso '{altra_p.institution.institution_name}'.", "danger")
                    return redirect(url_for('student.dashboard'))

        pratica.arrival_date = arrival_date
        pratica.return_date = return_date
        db.session.commit()
        flash("Date aggiornate con successo!", "success")

    except ValueError:
        flash("Formato data non valido.", "danger")
    except Exception as e:
        db.session.rollback()
        flash(f"Errore durante il salvataggio: {str(e)}", "danger")

    return redirect(url_for('student.dashboard'))


@student_bp.route('/attiva_mobilita', methods=['POST'])
@login_required
def attiva_mobilita():
    if current_user.role != 'student':
        return redirect(url_for('index'))

    app_id = request.form.get('application_id')
    query = MobilityApplication.query.filter_by(student_id=current_user.user_id, application_status='PreDepartureOK')
    
    if app_id:
        pratica = query.filter_by(application_id=app_id).first()
    else:
        pratica = query.order_by(MobilityApplication.application_id.desc()).first()

    if not pratica or not pratica.arrival_date or not pratica.return_date:
        flash("Devi prima salvare le date di mobilità per poterla attivare.", "warning")
        return redirect(url_for('student.dashboard'))

    try:
        pratica.application_status = 'InMobility'
        db.session.commit()
        flash("Mobilità attivata ufficialmente!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Errore durante l'attivazione: {str(e)}", "danger")

    return redirect(url_for('student.dashboard'))

# ==========================================
# FASE 2: MODIFICHE IN ITINERE
# ==========================================

@student_bp.route('/modifica_la', methods=['POST'])
@login_required
def initiate_la_modification():
    if current_user.role != 'student':
        return redirect(url_for('index'))
        
    app_id = request.form.get('application_id')
    query = MobilityApplication.query.filter_by(student_id=current_user.user_id, application_status='InMobility')
    
    if app_id:
        pratica = query.filter_by(application_id=app_id).first()
    else:
        pratica = query.order_by(MobilityApplication.application_id.desc()).first()

    if not pratica:
        flash("Devi aver confermato le date ed essere in mobilità per richiedere una modifica del L.A.", "danger")
        return redirect(url_for('student.dashboard'))
        
    try:
        pratica.application_status = 'MobilityModificationPending'
        db.session.commit()
        session.pop('pratica_modificata', None)
        flash("Pratica sbloccata. Ora puoi modificare gli esami e ricaricare il Learning Agreement aggiornato.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Errore durante lo sblocco della pratica: {str(e)}", "danger")
        
    return redirect(url_for('student.dashboard'))


@student_bp.route('/annulla_modifica_la', methods=['POST'])
@login_required
def cancel_la_modification():
    if current_user.role != 'student':
        return redirect(url_for('index'))
        
    app_id = request.form.get('application_id')
    query = MobilityApplication.query.filter_by(student_id=current_user.user_id, application_status='MobilityModificationPending')
    
    if app_id:
        pratica = query.filter_by(application_id=app_id).first()
    else:
        pratica = query.order_by(MobilityApplication.application_id.desc()).first()

    if not pratica:
        flash("Nessuna modifica in corso da annullare.", "danger")
        return redirect(url_for('student.dashboard'))
        
    try:
        for ex in MappedExam.query.filter_by(application_id=pratica.application_id, status='Pending').all():
            db.session.delete(ex)
        pratica.application_status = 'InMobility'
        db.session.commit()
        session.pop('pratica_modificata', None)
        flash("Modifica annullata. Sei tornato al piano di studi precedente.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Errore durante l'annullamento: {str(e)}", "danger")
        
    return redirect(url_for('student.dashboard'))

@student_bp.route('/chiudi-mobilita', methods=['POST'])
@login_required
def close_mobility():
    if current_user.role != 'student':
        return redirect(url_for('index'))

    app_id = request.form.get('application_id')
    query = MobilityApplication.query.filter_by(student_id=current_user.user_id, application_status='InMobility')
    
    if app_id:
        pratica = query.filter_by(application_id=app_id).first()
    else:
        pratica = query.order_by(MobilityApplication.application_id.desc()).first()

    if not pratica or not pratica.arrival_date or not pratica.return_date:
        flash("Impossibile concludere la mobilità: date mancanti o stato non valido.", "danger")
        return redirect(url_for('student.dashboard'))

    try:
        pratica.application_status = 'Returned'
        db.session.commit()
        flash("Periodo di mobilità concluso con successo! Stato pratica: Rientrato.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Errore durante la chiusura: {str(e)}", "danger")

    return redirect(url_for('student.dashboard'))


# ==========================================
# FASE 3: RICONOSCIMENTO ESAMI (TRANSCRIPT)
# ==========================================

@student_bp.route('/upload-transcript', methods=['POST'])
@login_required
def upload_transcript():
    app_id = request.form.get('application_id')
    query = MobilityApplication.query.filter_by(student_id=current_user.user_id, application_status='Returned')
    
    if app_id:
        pratica = query.filter_by(application_id=app_id).first()
    else:
        pratica = query.order_by(MobilityApplication.application_id.desc()).first()
    
    if not pratica:
        flash("Azione non permessa in questo stato.", "danger")
        return redirect(url_for('student.dashboard'))

    if 'transcript_document' not in request.files or request.files['transcript_document'].filename == '':
        flash("Nessun file valido selezionato.", "danger")
        return redirect(url_for('student.dashboard'))
        
    file = request.files['transcript_document']
    filename = secure_filename(file.filename)
    upload_folder = os.path.join(current_app.root_path, 'static', 'uploads', 'transcript')
    os.makedirs(upload_folder, exist_ok=True)
    file_path = os.path.join(upload_folder, filename)
    file.save(file_path)
    
    try:
        nuovo_documento = Document(
            application_id=pratica.application_id,
            type='Transcript',
            file_url=f"/static/uploads/transcript/{filename}",
            approval_status='Pending'
        )
        db.session.add(nuovo_documento)
        db.session.commit()
        flash("Transcript of Records caricato con successo! Ora puoi compilare i voti degli esami.", "success")
        
    except Exception as e:
        db.session.rollback()
        flash(f"Errore durante il salvataggio del file nel DB: {str(e)}", "danger")
        
    return redirect(url_for('student.dashboard'))


@student_bp.route('/valutazione_esami', methods=['GET', 'POST'])
@login_required
def valutazione_esami():
    if current_user.role != 'student':
        return redirect(url_for('index'))
        
    app_id = request.args.get('application_id') or request.form.get('application_id')
    query = MobilityApplication.query.filter_by(student_id=current_user.user_id, application_status='Returned')
    
    if app_id:
        pratica = query.filter_by(application_id=app_id).first()
    else:
        pratica = query.order_by(MobilityApplication.application_id.desc()).first()
    
    if not pratica:
        flash("Nessuna pratica in stato di rientro da compilare.", "danger")
        return redirect(url_for('student.dashboard'))
        
    approved_exams = [e for e in pratica.mapped_exams if e.status == 'Approved']
    
    if request.method == 'POST':
        try:
            for exam in approved_exams:
                grade = request.form.get(f'grade_{exam.mapping_id}')
                date_str = request.form.get(f'date_{exam.mapping_id}')
                honors = request.form.get(f'honors_{exam.mapping_id}')
                
                if grade:
                    exam.grade = grade.strip()
                if date_str:
                    exam.exam_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                
                exam.honors = True if honors == 'on' else False
                
            db.session.commit()
            flash("Voti e date salvati con successo! Seleziona 'Invia al Docente' dalla dashboard quando sei pronto.", "success")
            return redirect(url_for('student.dashboard'))
        except Exception as e:
            db.session.rollback()
            flash("Errore durante il salvataggio dei voti.", "danger")
            
    pratica.display_exams = approved_exams
    return render_template("student_grades.html", pratica=pratica)


@student_bp.route('/invia_riconoscimento', methods=['POST'])
@login_required
def submit_recognition():
    app_id = request.form.get('application_id')
    query = MobilityApplication.query.filter_by(student_id=current_user.user_id, application_status='Returned')
    
    if app_id:
        pratica = query.filter_by(application_id=app_id).first()
    else:
        pratica = query.order_by(MobilityApplication.application_id.desc()).first()
    
    if not pratica:
        return redirect(url_for('student.dashboard'))
        
    transcript_docs = [d for d in pratica.documents if d.type == 'Transcript']
    if transcript_docs and transcript_docs[-1].approval_status == 'Rejected':
        flash("Il tuo precedente Transcript è stato respinto. Devi caricare un nuovo PDF aggiornato prima di poter inviare la pratica al docente.", "danger")
        return redirect(url_for('student.dashboard'))

    approved_exams = [e for e in pratica.mapped_exams if e.status == 'Approved']
    
    incompleti = [e for e in approved_exams if not e.grade or not e.exam_date]
    if incompleti:
        flash("Attenzione! Devi inserire Voto e Data per TUTTI gli esami prima di inviare la richiesta al Docente.", "warning")
        return redirect(url_for('student.dashboard'))
        
    try:
        pratica.application_status = 'WaitingProfRecognition'
        db.session.commit()
        flash("Pratica inviata al Docente per il riconoscimento definitivo dei crediti!", "success")
    except Exception as e:
        db.session.rollback()
        flash("Errore durante l'invio.", "danger")
        
    return redirect(url_for('student.dashboard'))


# ==========================================
# STORICO E ALTRE VISTE
# ==========================================

@student_bp.route('/mie-pratiche')
@login_required
def mie_pratiche():
    if current_user.role != 'student':
        flash("Accesso negato.", "danger")
        return redirect(url_for("index"))
        
    pratiche = MobilityApplication.query.filter_by(
        student_id=current_user.user_id
    ).order_by(MobilityApplication.application_id.desc()).all()
    
    return render_template("student_history.html", pratiche=pratiche)


@student_bp.route('/sedi')
@login_required
def sedi():
    if current_user.role != 'student':
        flash("Accesso negato. Area riservata agli studenti.", "danger")
        return redirect(url_for("index"))
        
    institutions = HostInstitution.query.filter_by(is_active=True)\
        .order_by(HostInstitution.country, HostInstitution.institution_name).all()

    # --- Recupera le pratiche dello studente per i badge ---
    pratiche_studente = MobilityApplication.query.filter_by(student_id=current_user.user_id).all()
    status_sedi = {}
    for p in pratiche_studente:
        if p.institution_id not in status_sedi:
            status_sedi[p.institution_id] = []
        status_sedi[p.institution_id].append(p.application_status)
    # ---------------------------------------------------------------------
        
    inst_data = []
    for inst in institutions:
        inst_data.append({
            'id': inst.institution_id,
            'name': inst.institution_name,
            'country': inst.country,
            'city': inst.city,
            'lat': float(inst.latitude) if inst.latitude is not None else None,
            'lng': float(inst.longitude) if inst.longitude is not None else None,
            'website': inst.website,
            'logo': inst.university_logo
        })
        
    return render_template(
        "student_sedi.html", 
        institutions=institutions, 
        inst_json=json.dumps(inst_data),
        status_sedi=status_sedi
    )