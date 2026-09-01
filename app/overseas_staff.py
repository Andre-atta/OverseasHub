"""
Modulo Staff Overseas (Blueprint)
Gestisce la console di amministrazione, la visibilità globale delle pratiche d'Ateneo 
e le autorizzazioni pre-partenza + chiusura definitiva (Riconoscimento Voti).
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from sqlalchemy.exc import OperationalError
from app.models import db, MobilityApplication, Document, MappedExam
from datetime import datetime  # Import fondamentale per il timestamp

staff_bp = Blueprint('overseas_staff', __name__, url_prefix='/dashboard/ufficio')

@staff_bp.route('/')
@login_required
def dashboard():
    if current_user.role != 'overseas_staff':
        flash("Accesso negato. Area riservata all'Ufficio Amministrativo.", "danger")
        return redirect(url_for("index"))
        
    # L'ufficio gestisce SIA la Fase 1 (Pre-partenza) SIA la Fase 3 (Chiusura Voti)
    pratiche_da_gestire = MobilityApplication.query.filter(
        MobilityApplication.application_status.in_(['WaitingOffice', 'WaitingOfficeRecognition'])
    ).order_by(MobilityApplication.application_id.asc()).all()
    
    tutte_le_pratiche = MobilityApplication.query.order_by(
        MobilityApplication.application_id.desc()
    ).all()
    
    return render_template(
        "staff_dashboard.html", 
        pratiche_da_gestire=pratiche_da_gestire,
        tutte_le_pratiche=tutte_le_pratiche
    )

@staff_bp.route('/valuta/<int:app_id>', methods=['POST'])
@login_required
def evaluate_application(app_id):
    if current_user.role != 'overseas_staff':
        return redirect(url_for("index"))
        
    action = request.form.get('action')
    motivazione = request.form.get('motivazione', '').strip()
    
    try:
        pratica = MobilityApplication.query.with_for_update().get_or_404(app_id)
        
        # State Guard per prevenire che due operatori lavorino la stessa pratica
        if pratica.application_status not in ['WaitingOffice', 'WaitingOfficeRecognition']:
            db.session.rollback()
            flash(f"Conflitto rilevato: La pratica #{app_id} è già stata gestita.", "warning")
            return redirect(url_for('overseas_staff.dashboard'))
            
        is_recognition = (pratica.application_status == 'WaitingOfficeRecognition')
        doc_type = 'Transcript' if is_recognition else 'LA'
        
        documento = Document.query.filter_by(
            application_id=pratica.application_id, 
            type=doc_type
        ).order_by(Document.document_id.desc()).first()
        
        if action == 'approve':
            if is_recognition:
                # FASE 3: L'Ufficio chiude ufficialmente l'intera pratica in modo irreversibile
                pratica.application_status = 'Closed'
                messaggio = f"Pratica #{pratica.application_id} chiusa ufficialmente! Voti inseriti in carriera."
            else:
                # FASE 1: L'Ufficio autorizza la mobilità
                pratica.application_status = 'PreDepartureOK'
                for exam in pratica.mapped_exams:
                    if exam.status == 'Pending':
                        exam.status = 'Approved'
                messaggio = f"Pratica #{pratica.application_id} autorizzata alla partenza con successo."
            
            if documento:
                documento.approval_status = 'Approved'
                documento.edit_date = datetime.now()  # REGISTRAZIONE DATA AUTORIZZAZIONE UFFICIO
            flash(messaggio, "success")
            
        elif action == 'reject':
            if not motivazione:
                db.session.rollback()
                flash("È obbligatorio specificare una motivazione per il blocco della pratica.", "danger")
                return redirect(url_for('overseas_staff.dashboard'))
                
            if is_recognition:
                # FASE 3: Rifiuto, la palla torna allo studente che deve rifare i voti/transcript
                pratica.application_status = 'Returned'
            else:
                # FASE 1: Rifiuto, la palla torna in bozza
                pratica.application_status = 'Draft'
                
            if documento:
                documento.approval_status = 'Rejected'
                documento.rejection_reason = f"[BLOCCO UFFICIO] {motivazione}"
                documento.edit_date = datetime.now()  # REGISTRAZIONE DATA BLOCCO UFFICIO
                
            flash(f"Pratica #{pratica.application_id} bloccata per irregolarità amministrativa.", "warning")
            
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f"Errore: {str(e)}", "danger")
        
    return redirect(url_for('overseas_staff.dashboard'))