"""
Modulo Staff Overseas (Blueprint)
Gestisce la console di amministrazione, la visibilità globale delle pratiche d'Ateneo,
le autorizzazioni, e la gestione avanzata dell'anagrafica di sistema (es. Sedi).
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from sqlalchemy.exc import OperationalError, IntegrityError
from app.models import db, MobilityApplication, Document, HostInstitution
from datetime import datetime
import re

staff_bp = Blueprint('overseas_staff', __name__, url_prefix='/dashboard/ufficio')

@staff_bp.route('/')
@login_required
def dashboard():
    if current_user.role != 'overseas_staff':
        flash("Accesso negato. Area riservata all'Ufficio Amministrativo.", "danger")
        return redirect(url_for("index"))
        
    # Pratiche in attesa di approvazione amministrativa (Fase 1 e Fase 3)
    pratiche_da_gestire = MobilityApplication.query.filter(
        MobilityApplication.application_status.in_(['WaitingOffice', 'WaitingOfficeRecognition'])
    ).order_by(MobilityApplication.application_id.asc()).all()
    
    # Tutte le pratiche (Archivio Globale)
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
        
        # State Guard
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
                pratica.application_status = 'Closed'
                messaggio = f"Pratica #{pratica.application_id} chiusa ufficialmente! Voti inseriti in carriera."
            else:
                pratica.application_status = 'PreDepartureOK'
                for exam in pratica.mapped_exams:
                    if exam.status == 'Pending':
                        exam.status = 'Approved'
                messaggio = f"Pratica #{pratica.application_id} autorizzata alla partenza con successo."
            
            if documento:
                documento.approval_status = 'Approved'
                documento.edit_date = datetime.now()
            flash(messaggio, "success")
            
        elif action == 'reject':
            if not motivazione:
                db.session.rollback()
                flash("È obbligatorio specificare una motivazione per il blocco della pratica.", "danger")
                return redirect(url_for('overseas_staff.dashboard'))
                
            if is_recognition:
                pratica.application_status = 'Returned'
            else:
                pratica.application_status = 'Draft'
                
            if documento:
                documento.approval_status = 'Rejected'
                documento.rejection_reason = f"[BLOCCO UFFICIO] {motivazione}"
                documento.edit_date = datetime.now()
                
            flash(f"Pratica #{pratica.application_id} bloccata per irregolarità amministrativa.", "warning")
            
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f"Errore interno: {str(e)}", "danger")
        
    return redirect(url_for('overseas_staff.dashboard'))

# =======================================================
# GESTIONE ANAGRAFICA SEDI (INSTITUTIONS)
# =======================================================

@staff_bp.route('/institutions', methods=['GET'])
@login_required
def manage_institutions():
    """Mostra la tabella di tutte le sedi partner."""
    if current_user.role != 'overseas_staff':
        return redirect(url_for("index"))
        
    # Ordina per nome, tenendo sempre prima le attive e poi le disattivate
    institutions = HostInstitution.query.order_by(
        HostInstitution.is_active.desc(), 
        HostInstitution.institution_name.asc()
    ).all()
    
    return render_template("staff_institutions.html", institutions=institutions)

@staff_bp.route('/institutions/save', methods=['POST'])
@login_required
def save_institution():
    """Inserisce o Aggiorna una Sede con validazione blindata."""
    if current_user.role != 'overseas_staff':
        return redirect(url_for("index"))

    inst_id = request.form.get('institution_id', '').strip()
    name = request.form.get('institution_name', '').strip()
    country = request.form.get('country', '').strip()
    city = request.form.get('city', '').strip()
    website = request.form.get('website', '').strip() or None
    logo = request.form.get('university_logo', '').strip() or None
    
    # Parsing coordinate numeriche per evitare crash su DB
    try:
        lat_raw = request.form.get('latitude', '').strip()
        lng_raw = request.form.get('longitude', '').strip()
        latitude = float(lat_raw) if lat_raw else None
        longitude = float(lng_raw) if lng_raw else None
    except ValueError:
        flash("Latitudine e Longitudine devono essere valori numerici validi (es. 45.1234).", "danger")
        return redirect(url_for('overseas_staff.manage_institutions'))

    # Security Guard: Validazione Base Dati
    if len(name) < 2 or len(country) < 2 or len(city) < 2:
        flash("Nome Università, Città e Nazione sono obbligatori (min. 2 caratteri).", "danger")
        return redirect(url_for('overseas_staff.manage_institutions'))

    try:
        if inst_id:
            # === UPDATE (Modifica) ===
            institution = HostInstitution.query.get_or_404(int(inst_id))
            institution.institution_name = name
            institution.country = country
            institution.city = city
            institution.website = website
            institution.university_logo = logo
            institution.latitude = latitude
            institution.longitude = longitude
            flash(f"L'istituzione {name} è stata aggiornata con successo.", "success")
        else:
            # === INSERT (Creazione) ===
            # Controlliamo che l'università non esista già per evitare duplicati
            existing = HostInstitution.query.filter(
                HostInstitution.institution_name.ilike(name),
                HostInstitution.country.ilike(country)
            ).first()
            
            if existing:
                flash(f"L'istituzione {name} in {country} è già presente a sistema.", "warning")
                return redirect(url_for('overseas_staff.manage_institutions'))
                
            new_inst = HostInstitution(
                institution_name=name,
                country=country,
                city=city,
                website=website,
                university_logo=logo,
                latitude=latitude,
                longitude=longitude,
                is_active=True # Di default una nuova università è attiva
            )
            db.session.add(new_inst)
            flash(f"Nuova istituzione partner creata: {name}.", "success")
            
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("Errore di integrità del database. L'istituzione potrebbe esistere già.", "danger")
    except Exception as e:
        db.session.rollback()
        flash(f"Errore di sistema: {str(e)}", "danger")

    return redirect(url_for('overseas_staff.manage_institutions'))

@staff_bp.route('/institutions/toggle/<int:inst_id>', methods=['POST'])
@login_required
def toggle_institution(inst_id):
    """Abilita o disabilita una sede in modo che gli studenti non possano più sceglierla."""
    if current_user.role != 'overseas_staff':
        return redirect(url_for("index"))

    try:
        institution = HostInstitution.query.get_or_404(inst_id)
        
        # Inverti lo stato boolean
        institution.is_active = not institution.is_active
        
        stato_testo = "riabilitata" if institution.is_active else "disabilitata"
        flash(f"L'università {institution.institution_name} è stata {stato_testo}.", "success" if institution.is_active else "warning")
        
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash("Errore durante il cambio di stato.", "danger")
        
    return redirect(url_for('overseas_staff.manage_institutions'))