"""
=======================================================================
OverseasHub - Academic Coordinator (Lecturer) Blueprint
=======================================================================

-------------------------------------------------------
Manages the academic validation workflow for mobility applications.
Handles three distinct state transitions:

1. Phase 1 (Pre-Departure): Learning Agreement validation.

2. Phase 2 (In-Mobility): In-itinere Study Plan modifications (with Rollback logic).

3. Phase 3 (Return): Grade and Transcript academic validation.

Security & Architectural Notes:
- Strict RBAC: All routes verify current_user.role == 'lecturer'.
- Anti-IDOR: Route evaluations enforce lecturer_id == current_user.user_id.
- State Guards: State transitions are blocked if application is in wrong state.
=======================================================================
""" 

from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user

from app.models import db, MobilityApplication, Document, MappedExam

lecturer_bp = Blueprint('lecturer', __name__, url_prefix='/dashboard/docente')


@lecturer_bp.route('/')
@login_required
def dashboard():
    """
    Renders the active dashboard for the Lecturer.
    Partitions applications into 'Pending Action' and 'Historical Archive'.
    Dynamically loads the correct subset of exams (Pending vs Approved) 
    based on the application's current state.
    """
    if current_user.role != 'lecturer':
        return redirect(url_for("index"))
        
    all_applications = MobilityApplication.query.filter_by(
        lecturer_id=current_user.user_id
    ).order_by(MobilityApplication.application_id.desc()).all()
    
    pending_apps = []
    history_apps = []
    
    for app in all_applications:
        # FASE 3: Added 'WaitingProfRecognition' for final validations
        if app.application_status in ['WaitingProf', 'MobilityModificationPending', 'WaitingProfRecognition']:
            pending_exams = [e for e in app.mapped_exams if e.status == 'Pending']
            approved_exams = [e for e in app.mapped_exams if e.status == 'Approved']
            
            # Show pending changes if they exist; otherwise, fallback to approved exams
            app.display_exams = pending_exams if pending_exams else approved_exams
            app.old_exams = approved_exams
            
            pending_apps.append(app)
            
        # Drafts are invisible to the lecturer until officially submitted
        elif app.application_status != 'Draft':
            app.display_exams = [e for e in app.mapped_exams if e.status == 'Approved']
            history_apps.append(app)
            
        # Edge Case: Drafts that were previously rejected by the lecturer
        else:
            doc = Document.query.filter_by(
                application_id=app.application_id, 
                type='LA'
            ).order_by(Document.document_id.desc()).first()
            
            if doc and doc.approval_status == 'Rejected':
                app.display_exams = [e for e in app.mapped_exams if e.status == 'Approved']
                history_apps.append(app)
    
    return render_template(
        "lecturer_dashboard.html", 
        pratiche_in_attesa=pending_apps, 
        pratiche_storico=history_apps
    )


@lecturer_bp.route('/valuta/<int:app_id>', methods=['POST'])
@login_required
def evaluate_application(app_id):
    """
    Core State Machine Processor for academic validations.
    Handles Approvals/Rejections across all three mobility phases.
    Implements a strict Rollback protocol for rejected in-itinere modifications.
    """
    if current_user.role != 'lecturer':
        abort(403)

   
    application = MobilityApplication.query.filter_by(
        application_id=app_id,
        lecturer_id=current_user.user_id
    ).first_or_404()

   
    valid_states = ['WaitingProf', 'MobilityModificationPending', 'WaitingProfRecognition']
    if application.application_status not in valid_states:
        flash("Operazione non consentita: la pratica non è attualmente in uno stato valutabile.", "danger")
        return redirect(url_for('lecturer.dashboard'))

    action = request.form.get('action')
    rejection_reason = request.form.get('motivazione', '').strip()
    
    try:
        # Determine the target document based on the current mobility phase
        if application.application_status == 'WaitingProfRecognition':
            target_doc_type = 'Transcript'
        else:
            target_doc_type = 'LA'
            
        # Strictly fetch the document that is currently 'Pending'
        document = Document.query.filter_by(
            application_id=application.application_id, 
            type=target_doc_type,
            approval_status='Pending'
        ).order_by(Document.document_id.desc()).first()
        
        
        if not document:
            flash(f"Anomalia rilevata: Nessun documento di tipo '{target_doc_type}' in attesa di approvazione.", "danger")
            return redirect(url_for('lecturer.dashboard'))
        
        # ==========================================
        # APPROVAL LOGIC
        # ==========================================
        if action == 'approve':
            if application.application_status == 'MobilityModificationPending':
                # --- PHASE 2: IN-ITINERE MODIFICATION APPROVAL ---
                pending_exams = MappedExam.query.filter_by(application_id=application.application_id, status='Pending').all()
                
                # Apply changes ONLY if there are pending modifications.
                if pending_exams:
                    for old_exam in MappedExam.query.filter_by(application_id=application.application_id, status='Approved').all():
                        db.session.delete(old_exam)
                    for new_exam in pending_exams:
                        new_exam.status = 'Approved'
                
                application.application_status = 'InMobility'
                msg = "Modifica in itinere approvata! Il nuovo Learning Agreement è ora ufficiale."
                
            elif application.application_status == 'WaitingProfRecognition':
                # --- PHASE 3: GRADE RECOGNITION APPROVAL ---
                application.application_status = 'WaitingOfficeRecognition'
                msg = "Voti approvati e pratica inviata all'Ufficio Overseas per la convalida finale."
                
            else:
                # --- PHASE 1: PRE-DEPARTURE LA APPROVAL ---
                application.application_status = 'WaitingOffice'
                msg = "Learning Agreement approvato. Inviato all'Ufficio Overseas."
            
            # Essendo passati dal FIX 3, sappiamo per certo che "document" esiste
            document.approval_status = 'Approved'
            document.edit_date = datetime.now() # Register Approval Timestamp
            flash(msg, "success")
            
        # ==========================================
        # REJECTION LOGIC
        # ==========================================
        elif action == 'reject':
            if not rejection_reason:
                db.session.rollback()
                flash("Devi fornire una motivazione per il blocco accademico.", "danger")
                return redirect(url_for('lecturer.dashboard'))

            if application.application_status == 'MobilityModificationPending':
                # --- PHASE 2: IN-ITINERE ROLLBACK PROTOCOL ---
                for shadow_exam in MappedExam.query.filter_by(application_id=application.application_id, status='Pending').all():
                    db.session.delete(shadow_exam)
                
                application.application_status = 'InMobility'
                flash("Modifica rifiutata. Eseguito rollback: è stato ripristinato il piano di studi precedente.", "warning")
                
            elif application.application_status == 'WaitingProfRecognition':
                # --- PHASE 3: GRADE RECOGNITION REJECTION ---
                application.application_status = 'Returned'
                flash("Riconoscimento rifiutato. Lo studente dovrà correggere i voti inseriti.", "warning")
                
            else:
                # --- PHASE 1: PRE-DEPARTURE LA REJECTION ---
                application.application_status = 'Draft'
                flash("Pratica rifiutata in pre-partenza.", "warning")
                
            # Essendo passati dal FIX 3, sappiamo per certo che "document" esiste
            document.approval_status = 'Rejected'
            document.rejection_reason = f"[BLOCCO DOCENTE] {rejection_reason}"
            document.edit_date = datetime.now() # Register Rejection Timestamp
            
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f"Errore critico di validazione: {str(e)}", "danger")
        
    return redirect(url_for('lecturer.dashboard'))


@lecturer_bp.route('/history')
@login_required
def history():
    """
    Renders the dedicated historical archive for the Lecturer.
    Displays all applications previously managed, excluding current Drafts.
    """
    if current_user.role != 'lecturer':
        abort(403)
        
    history_applications = MobilityApplication.query.filter(
        MobilityApplication.lecturer_id == current_user.user_id,
        MobilityApplication.application_status != 'Draft'
    ).order_by(MobilityApplication.application_id.desc()).all()
    
    # Isolate only officially approved exams for historical display
    for app in history_applications:
        app.display_exams = [e for e in app.mapped_exams if e.status == 'Approved']
    
    return render_template('lecturer_history.html', pratiche=history_applications)