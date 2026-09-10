"""
Modulo Staff Overseas (Blueprint)
Gestisce la console di amministrazione, la visibilità globale delle pratiche d'Ateneo,
le autorizzazioni, l'anagrafica di sistema (Sedi, Docenti, Studenti) e la sezione Statistiche.
"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func
from werkzeug.utils import secure_filename
from datetime import datetime
import os

from app.models import (
    db, MobilityApplication, Document, HostInstitution, 
    User, Lecturer, Student, MappedExam
)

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
    
    return render_template(
        "staff_dashboard.html", 
        pratiche_da_gestire=pratiche_da_gestire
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
# GESTIONE ARCHIVIO GLOBALE
# =======================================================

@staff_bp.route("/archivio-globale")
@login_required
def global_archive():
    """Visualizza tutte le pratiche di sistema (Pagina Dedicata)."""
    if current_user.role != 'overseas_staff':
        return redirect(url_for('index'))
    
    tutte_le_pratiche = MobilityApplication.query.order_by(
        MobilityApplication.application_id.desc()
    ).all()
    
    return render_template("staff_archive.html", tutte_le_pratiche=tutte_le_pratiche)

# =======================================================
# SEZIONE STATISTICHE & ANALYTICS GLOBALI
# =======================================================

@staff_bp.route('/statistiche')
@login_required
def global_statistics():
    """Calcola aggregazioni SQL e renderizza la dashboard di reportistica."""
    if current_user.role != 'overseas_staff':
        flash("Accesso negato. Area riservata all'Ufficio Overseas.", "danger")
        return redirect(url_for("index"))

    # 1. Metriche KPI Base (Sostituito total_cfu con total_lecturers)
    total_apps = MobilityApplication.query.count()
    active_students = db.session.query(func.count(func.distinct(MobilityApplication.student_id))).scalar() or 0
    active_institutions = HostInstitution.query.filter_by(is_active=True).count()
    total_lecturers = Lecturer.query.count()

    # 2. Pipeline Stati Pratiche
    status_raw = db.session.query(
        MobilityApplication.application_status, func.count(MobilityApplication.application_id)
    ).group_by(MobilityApplication.application_status).all()
    status_dict = {str(s): c for s, c in status_raw}

    # 3. Flusso per Anno Accademico
    year_data = db.session.query(
        MobilityApplication.academic_year, func.count(MobilityApplication.application_id)
    ).group_by(MobilityApplication.academic_year).order_by(MobilityApplication.academic_year.asc()).all()

    # 4. Top 5 Istituzioni Partner per numero pratiche
    top_institutions = db.session.query(
        HostInstitution.institution_name, func.count(MobilityApplication.application_id)
    ).join(MobilityApplication).group_by(HostInstitution.institution_name).order_by(
        func.count(MobilityApplication.application_id).desc()
    ).limit(5).all()

    # 5. Periodo Previsto (1° Sem, 2° Sem, Anno Intero)
    period_data = db.session.query(
        MobilityApplication.expected_period, func.count(MobilityApplication.application_id)
    ).group_by(MobilityApplication.expected_period).all()

    # 6. Top 5 Corsi di Studio degli Studenti Coinvolti
    top_courses = db.session.query(
        Student.study_course, func.count(MobilityApplication.application_id)
    ).join(MobilityApplication, Student.user_id == MobilityApplication.student_id).group_by(
        Student.study_course
    ).order_by(func.count(MobilityApplication.application_id).desc()).limit(5).all()

    # 7. Carico Pratiche per Dipartimento Docente
    dept_data = db.session.query(
        Lecturer.department, func.count(MobilityApplication.application_id)
    ).join(MobilityApplication, Lecturer.user_id == MobilityApplication.lecturer_id).group_by(
        Lecturer.department
    ).order_by(func.count(MobilityApplication.application_id).desc()).limit(5).all()

    analytics = {
        'total_apps': total_apps,
        'active_students': active_students,
        'active_institutions': active_institutions,
        'total_lecturers': total_lecturers,
        'years': {'labels': [y[0] for y in year_data], 'values': [y[1] for y in year_data]},
        'statuses': {
            'labels': ['In Bozza', 'Valutazione Docenti', 'Verifica Ufficio', 'Autorizzate', 'In Mobilità', 'Rientrati / Conclusi'],
            'values': [
                status_dict.get('Draft', 0),
                status_dict.get('WaitingProf', 0) + status_dict.get('WaitingProfRecognition', 0) + status_dict.get('MobilityModificationPending', 0),
                status_dict.get('WaitingOffice', 0) + status_dict.get('WaitingOfficeRecognition', 0),
                status_dict.get('PreDepartureOK', 0),
                status_dict.get('InMobility', 0),
                status_dict.get('Returned', 0) + status_dict.get('Closed', 0)
            ]
        },
        'institutions': {'labels': [i[0] for i in top_institutions], 'values': [i[1] for i in top_institutions]},
        'periods': {'labels': [str(p[0]) for p in period_data], 'values': [p[1] for p in period_data]},
        'courses': {'labels': [c[0] for c in top_courses], 'values': [c[1] for c in top_courses]},
        'departments': {'labels': [d[0] for d in dept_data], 'values': [d[1] for d in dept_data]}
    }

    return render_template('staff_statistics.html', data=analytics)
# =======================================================
# GESTIONE ANAGRAFICA SEDI (INSTITUTIONS)
# =======================================================

@staff_bp.route('/institutions', methods=['GET'])
@login_required
def manage_institutions():
    """Mostra la tabella di tutte le sedi partner."""
    if current_user.role != 'overseas_staff':
        return redirect(url_for("index"))
        
    institutions = HostInstitution.query.order_by(
        HostInstitution.is_active.desc(), 
        HostInstitution.institution_name.asc()
    ).all()
    
    return render_template("staff_institutions.html", institutions=institutions)

@staff_bp.route('/institutions/save', methods=['POST'])
@login_required
def save_institution():
    """Inserisce o Aggiorna una Sede gestendo l'upload del logo e lo stato attivo."""
    if current_user.role != 'overseas_staff':
        return redirect(url_for("index"))

    inst_id = request.form.get('institution_id', '').strip()
    name = request.form.get('institution_name', '').strip()
    country = request.form.get('country', '').strip()
    city = request.form.get('city', '').strip()
    website = request.form.get('website', '').strip() or None
    
    is_active_form = request.form.get('is_active') == 'true'
    
    try:
        lat_raw = request.form.get('latitude', '').strip()
        lng_raw = request.form.get('longitude', '').strip()
        latitude = float(lat_raw) if lat_raw else None
        longitude = float(lng_raw) if lng_raw else None
    except ValueError:
        flash("Latitudine e Longitudine devono essere valori numerici validi (es. 45.1234).", "danger")
        return redirect(url_for('overseas_staff.manage_institutions'))

    if len(name) < 2 or len(country) < 2 or len(city) < 2:
        flash("Nome Università, Città e Nazione sono obbligatori (min. 2 caratteri).", "danger")
        return redirect(url_for('overseas_staff.manage_institutions'))

    try:
        if inst_id:
            # === UPDATE ===
            inst = HostInstitution.query.get_or_404(int(inst_id))
            inst.institution_name = name
            inst.country = country
            inst.city = city
            inst.website = website
            inst.latitude = latitude
            inst.longitude = longitude
            inst.is_active = is_active_form 
            msg = f"L'istituzione {name} è stata aggiornata con successo."
        else:
            # === INSERT ===
            existing = HostInstitution.query.filter(
                HostInstitution.institution_name.ilike(name),
                HostInstitution.country.ilike(country)
            ).first()
            
            if existing:
                flash(f"L'istituzione {name} in {country} è già presente a sistema.", "warning")
                return redirect(url_for('overseas_staff.manage_institutions'))
                
            inst = HostInstitution(
                institution_name=name,
                country=country,
                city=city,
                website=website,
                latitude=latitude,
                longitude=longitude,
                is_active=is_active_form 
            )
            db.session.add(inst)
            msg = f"Nuova istituzione partner creata: {name}."

        # Gestione Upload Logo
        if 'university_logo' in request.files:
            file = request.files['university_logo']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                upload_folder = os.path.join(current_app.root_path, 'static', 'images', 'logo')
                os.makedirs(upload_folder, exist_ok=True)
                file_path = os.path.join(upload_folder, filename)
                file.save(file_path)
                inst.university_logo = f"/static/images/logo/{filename}"

        db.session.commit()
        flash(msg, "success")
        
    except IntegrityError:
        db.session.rollback()
        flash("Errore di integrità. L'istituzione potrebbe esistere già.", "danger")
    except Exception as e:
        db.session.rollback()
        flash(f"Errore di sistema: {str(e)}", "danger")

    return redirect(url_for('overseas_staff.manage_institutions'))

@staff_bp.route('/institutions/delete/<int:inst_id>', methods=['POST'])
@login_required
def delete_institution(inst_id):
    """Elimina definitivamente una sede se non ha pratiche associate."""
    if current_user.role != 'overseas_staff':
        return redirect(url_for("index"))

    try:
        inst = HostInstitution.query.get_or_404(inst_id)
        
        if len(inst.applications) > 0:
            flash(f"Azione negata. {inst.institution_name} ha {len(inst.applications)} pratiche associate.", "danger")
            return redirect(url_for('overseas_staff.manage_institutions'))
            
        db.session.delete(inst)
        db.session.commit()
        flash("Sede universitaria eliminata definitivamente.", "success")
        
    except IntegrityError:
        db.session.rollback()
        flash("Errore di vincolo: impossibile eliminare una sede con dati collegati.", "danger")
    except Exception as e:
        db.session.rollback()
        flash(f"Errore critico: {str(e)}", "danger")

    return redirect(url_for('overseas_staff.manage_institutions'))

@staff_bp.route('/institutions/toggle/<int:inst_id>', methods=['POST'])
@login_required
def toggle_institution(inst_id):
    """Abilita o disabilita una sede in modo che gli studenti non possano più sceglierla."""
    if current_user.role != 'overseas_staff':
        return redirect(url_for("index"))

    try:
        institution = HostInstitution.query.get_or_404(inst_id)
        institution.is_active = not institution.is_active
        
        stato_testo = "riabilitata" if institution.is_active else "disabilitata"
        flash(f"L'università {institution.institution_name} è stata {stato_testo}.", "success" if institution.is_active else "warning")
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash("Errore durante il cambio di stato.", "danger")
        
    return redirect(url_for('overseas_staff.manage_institutions'))

# =======================================================
# GESTIONE ANAGRAFICA DOCENTI
# =======================================================

@staff_bp.route('/lecturers', methods=['GET'])
@login_required
def manage_lecturers():
    """Mostra la directory del corpo docenti."""
    if current_user.role != 'overseas_staff':
        return redirect(url_for("index"))
        
    lecturers = Lecturer.query.join(User).order_by(User.last_name.asc()).all()
    
    return render_template("staff_lecturers.html", lecturers=lecturers)

@staff_bp.route('/lecturers/save', methods=['POST'])
@login_required
def save_lecturer_info():
    """Aggiorna i recapiti del docente (Ufficio, Telefono, Dipartimento)."""
    if current_user.role != 'overseas_staff':
        return redirect(url_for("index"))

    user_id = request.form.get('user_id')
    
    try:
        lecturer = Lecturer.query.get_or_404(user_id)
        lecturer.department = request.form.get('department', '').strip()
        lecturer.office_number = request.form.get('office_number', '').strip()
        lecturer.personal_phone = request.form.get('personal_phone', '').strip() or None
        
        db.session.commit()
        flash(f"Dati del docente {lecturer.user.first_name} {lecturer.user.last_name} aggiornati.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Errore di sistema: {str(e)}", "danger")

    return redirect(url_for('overseas_staff.manage_lecturers'))

# =======================================================
# GESTIONE ANAGRAFICA STUDENTI
# =======================================================

@staff_bp.route('/students', methods=['GET'])
@login_required
def manage_students():
    """Mostra la directory degli studenti iscritti a sistema."""
    if current_user.role != 'overseas_staff':
        return redirect(url_for("index"))
        
    students = Student.query.join(User).order_by(User.last_name.asc()).all()
    
    return render_template("staff_students.html", students=students)