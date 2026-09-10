from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.models import db, MobilityApplication, Document, MappedExam
from datetime import datetime  # Import fondamentale per registrare l'istante della decisione
from flask import abort

lecturer_bp = Blueprint('lecturer', __name__, url_prefix='/dashboard/docente')

@lecturer_bp.route('/')
@login_required
def dashboard():
    if current_user.role != 'lecturer':
        return redirect(url_for("index"))
        
    pratiche_tutte = MobilityApplication.query.filter_by(
        lecturer_id=current_user.user_id
    ).order_by(MobilityApplication.application_id.desc()).all()
    
    pratiche_in_attesa = []
    pratiche_storico = []
    
    for p in pratiche_tutte:
        # FASE 3: Aggiunto stato 'WaitingProfRecognition' per le valutazioni finali
        if p.application_status in ['WaitingProf', 'MobilityModificationPending', 'WaitingProfRecognition']:
            pending_exams = [e for e in p.mapped_exams if e.status == 'Pending']
            approved_exams = [e for e in p.mapped_exams if e.status == 'Approved']
            
            p.display_exams = pending_exams if pending_exams else approved_exams
            p.old_exams = approved_exams
            
            pratiche_in_attesa.append(p)
            
        elif p.application_status != 'Draft':
            p.display_exams = [e for e in p.mapped_exams if e.status == 'Approved']
            pratiche_storico.append(p)
        else:
            doc = Document.query.filter_by(application_id=p.application_id, type='LA').order_by(Document.document_id.desc()).first()
            if doc and doc.approval_status == 'Rejected':
                p.display_exams = [e for e in p.mapped_exams if e.status == 'Approved']
                pratiche_storico.append(p)
    
    return render_template("lecturer_dashboard.html", pratiche_in_attesa=pratiche_in_attesa, pratiche_storico=pratiche_storico)

@lecturer_bp.route('/valuta/<int:app_id>', methods=['POST'])
@login_required
def evaluate_application(app_id):
    pratica = MobilityApplication.query.get_or_404(app_id)
    action = request.form.get('action')
    motivazione = request.form.get('motivazione', '').strip()
    
    try:
        # FASE 3: Distinguiamo se stiamo valutando un LA o un Transcript
        if pratica.application_status == 'WaitingProfRecognition':
            documento = Document.query.filter_by(application_id=pratica.application_id, type='Transcript').order_by(Document.document_id.desc()).first()
        else:
            documento = Document.query.filter_by(application_id=pratica.application_id, type='LA').order_by(Document.document_id.desc()).first()
        
        if action == 'approve':
            if pratica.application_status == 'MobilityModificationPending':
                
                # --- LA MAGIA DEL ROLLBACK IN ITINERE (ACCETTAZIONE) CON FIX EDGE CASE ---
                pending_exams = MappedExam.query.filter_by(application_id=pratica.application_id, status='Pending').all()
                
                # Applica il cambio esami SOLO se ci sono modifiche pendenti, 
                # altrimenti lo studente ha solo aggiornato il PDF e non tocchiamo il DB esami.
                if pending_exams:
                    for ex in MappedExam.query.filter_by(application_id=pratica.application_id, status='Approved').all():
                        db.session.delete(ex)
                    for exam in pending_exams:
                        exam.status = 'Approved'
                
                pratica.application_status = 'InMobility'
                messaggio = "Modifica in itinere approvata! Il nuovo Learning Agreement è ora ufficiale."
                
            elif pratica.application_status == 'WaitingProfRecognition':
                # FASE 3: Approvazione dei voti finali da parte del docente
                pratica.application_status = 'WaitingOfficeRecognition'
                messaggio = "Voti approvati e pratica inviata all'Ufficio Overseas per la convalida finale."
                
            else:
                # Pre-partenza (FASE 1): Va all'ufficio.
                pratica.application_status = 'WaitingOffice'
                messaggio = "Learning Agreement approvato. Inviato all'Ufficio Overseas."
            
            if documento:
                documento.approval_status = 'Approved'
                documento.edit_date = datetime.now()  # REGISTRAZIONE TIMESTAMP APPROVAZIONE
            flash(messaggio, "success")
            
        elif action == 'reject':
            if pratica.application_status == 'MobilityModificationPending':
                # --- IL GRANDE ROLLBACK IN ITINERE (RIFIUTO) ---
                for ex in MappedExam.query.filter_by(application_id=pratica.application_id, status='Pending').all():
                    db.session.delete(ex)
                
                pratica.application_status = 'InMobility'
                flash("Modifica rifiutata. Rollback eseguito: ripristinato il piano di studi precedente.", "warning")
                
            elif pratica.application_status == 'WaitingProfRecognition':
                # FASE 3: Rifiuto dei voti
                pratica.application_status = 'Returned'
                flash("Riconoscimento rifiutato. Lo studente dovrà correggere i voti inseriti.", "warning")
                
            else:
                pratica.application_status = 'Draft'
                flash("Pratica rifiutata in pre-partenza.", "warning")
                
            if documento:
                documento.approval_status = 'Rejected'
                documento.rejection_reason = motivazione
                documento.edit_date = datetime.now()  # REGISTRAZIONE TIMESTAMP RIFIUTO
            
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f"Errore: {str(e)}", "danger")
        
    return redirect(url_for('lecturer.dashboard'))

@lecturer_bp.route('/history')
@login_required
def history():
    # Verifica che l'utente sia un Docente (usando il controllo corretto)
    if current_user.role != 'lecturer':
        abort(403)
        
    # Recupera tutte le pratiche (tranne quelle in bozza non inviate) assegnate a questo docente
    pratiche_storico = MobilityApplication.query.filter(
        MobilityApplication.lecturer_id == current_user.user_id,
        MobilityApplication.application_status != 'Draft'
    ).order_by(MobilityApplication.application_id.desc()).all()
    
    # Preparazione dei dati (come fai nella dashboard) per mostrare gli esami giusti
    for p in pratiche_storico:
        # Recuperiamo solo gli esami mappati che sono approvati
        p.display_exams = [e for e in p.mapped_exams if e.status == 'Approved']
    
    return render_template('lecturer_history.html', pratiche=pratiche_storico)