"""
Modulo di Autenticazione (Blueprint)
Gestisce registrazione, login, OTP, recupero password e impostazioni profilo.
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session, current_app
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer
from datetime import datetime
import random
import time
import re
import traceback

from app.models import db, User, Student, Lecturer, OverseasStaff

auth_bp = Blueprint('auth', __name__)

def redirect_to_dashboard(user):
    if user.role == 'student':
        return redirect(url_for("student.dashboard"))
    elif user.role == 'lecturer':
        return redirect(url_for("lecturer.dashboard"))
    elif user.role == 'overseas_staff':
        return redirect(url_for("overseas_staff.dashboard"))
    return redirect(url_for("index"))

def check_password_complexity(password):
    if len(password) < 8: return False
    if not re.search(r"[A-Z]", password): return False
    if not re.search(r"\d", password): return False
    if not re.search(r"[!@#$%^&*()_+={}\[\]|\\:;\"'<>,.?/-]", password): return False
    return True

@auth_bp.route("/api/check-email", methods=["POST"])
def check_email():
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    if not email or "@" not in email:
        return jsonify({"available": False, "message": "Email non valida"}), 400
    user_exists = User.query.filter_by(email=email).first() is not None
    return jsonify({"available": not user_exists})

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect_to_dashboard(current_user)

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        cognome = request.form.get("cognome", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        conferma_password = request.form.get("conferma_password", "")
        data_nascita_str = request.form.get("data_nascita", "").strip()
        ruolo = request.form.get("ruolo", "").strip()
        telefono = request.form.get("telefono", "").strip() or None
        via = request.form.get("via", "").strip() or None
        citta = request.form.get("citta", "").strip() or None
        provincia = request.form.get("provincia", "").strip().upper() or None
        cap_str = request.form.get("cap", "").strip()

        if not nome or not cognome or not email or not password or not ruolo or not data_nascita_str:
            flash("I campi contrassegnati con l'asterisco (*) sono obbligatori.", "danger")
            return redirect(url_for("auth.register"))

        email_regex = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
        if not email_regex.match(email):
            flash("Formato email non valido.", "danger")
            return redirect(url_for("auth.register"))

        cap = None
        if cap_str:
            if not cap_str.isdigit() or len(cap_str) != 5:
                flash("Il CAP deve contenere esattamente 5 cifre numeriche.", "danger")
                return redirect(url_for("auth.register"))
            cap = int(cap_str)

        if password != conferma_password:
            flash("Le password non coincidono.", "danger")
            return redirect(url_for("auth.register"))

        if not check_password_complexity(password):
            flash("La password deve contenere almeno 8 caratteri, una maiuscola, un numero e un carattere speciale.", "danger")
            return redirect(url_for("auth.register"))

        if User.query.filter_by(email=email).first():
            flash("Email già registrata nel sistema.", "danger")
            return redirect(url_for("auth.register"))

        try:
            data_nascita = datetime.strptime(data_nascita_str, "%Y-%m-%d").date()
            oggi = datetime.today().date()
            eta = oggi.year - data_nascita.year - ((oggi.month, oggi.day) < (data_nascita.month, data_nascita.day))
            
            if eta < 18:
                flash("Devi essere maggiorenne per registrarti.", "danger")
                return redirect(url_for("auth.register"))

            nuovo_utente = User(
                first_name=nome, last_name=cognome, email=email,
                password_hash=generate_password_hash(password),
                birth_date=data_nascita, street=via, city=citta,
                zip_code=cap, province=provincia, personal_phone=telefono
            )
            db.session.add(nuovo_utente)
            db.session.flush()

            pk_id = nuovo_utente.user_id

            if ruolo == "studente":
                matricola = request.form.get("matricola", "").strip()
                corso_laurea = request.form.get("corso_laurea", "").strip()
                
                if not matricola or not corso_laurea:
                    flash("Matricola e Corso di Laurea sono obbligatori.", "danger")
                    db.session.rollback()
                    return redirect(url_for("auth.register"))
                
                if Student.query.filter_by(matriculation_number=matricola).first():
                    flash("Matricola già presente a sistema.", "danger")
                    db.session.rollback()
                    return redirect(url_for("auth.register"))
                    
                profilo = Student(user_id=pk_id, matriculation_number=matricola, study_course=corso_laurea)
                db.session.add(profilo)

            elif ruolo == "docente":
                dipartimento = request.form.get("dipartimento", "").strip()
                ufficio = request.form.get("ufficio_docente", "").strip() or None
                
                if not dipartimento:
                    flash("Seleziona il dipartimento di afferenza.", "danger")
                    db.session.rollback()
                    return redirect(url_for("auth.register"))
                    
                profilo = Lecturer(user_id=pk_id, department=dipartimento, office_number=ufficio)
                db.session.add(profilo)

            elif ruolo == "ufficio":
                codice_personale = request.form.get("codice_personale", "").strip()
                
                if not codice_personale:
                    flash("Codice identificativo ufficio obbligatorio.", "danger")
                    db.session.rollback()
                    return redirect(url_for("auth.register"))
                    
                if OverseasStaff.query.filter_by(staff_code=codice_personale).first():
                    flash("Codice staff già in uso.", "danger")
                    db.session.rollback()
                    return redirect(url_for("auth.register"))
                    
                profilo = OverseasStaff(user_id=pk_id, staff_code=codice_personale)
                db.session.add(profilo)
            else:
                flash("Ruolo selezionato non valido.", "danger")
                db.session.rollback()
                return redirect(url_for("auth.register"))

            db.session.commit()
            flash("Registrazione completata. Effettua il login.", "success")
            return redirect(url_for("auth.login"))

        except ValueError:
            db.session.rollback()
            flash("Formato della data di nascita non valido.", "danger")
            return redirect(url_for("auth.register"))
        except Exception as e:
            db.session.rollback()
            traceback.print_exc()
            flash(f"ERRORE CRITICO: {str(e)}", "danger")
            return redirect(url_for("auth.register"))

    return render_template("register.html")

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect_to_dashboard(current_user)

    if request.method == "POST":
        for key in ['pending_user_id', 'otp', 'otp_time', 'otp_attempts', 'pending_remember']:
            session.pop(key, None)

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember"))

        utente = User.query.filter_by(email=email).first()

        if not utente or not check_password_hash(utente.password_hash, password):
            flash("Credenziali non valide.", "danger")
            return redirect(url_for("auth.login"))

        if utente.role == 'student':
            login_user(utente, remember=remember)
            return redirect_to_dashboard(utente)
        else:
            session['pending_user_id'] = utente.user_id
            session['pending_remember'] = remember
            return redirect(url_for("auth.verify_otp"))

    return render_template("login.html")

@auth_bp.route("/verify_otp", methods=["GET", "POST"])
def verify_otp():
    if current_user.is_authenticated:
        return redirect_to_dashboard(current_user)

    pending_user_id = session.get('pending_user_id')
    if not pending_user_id:
        flash("Sessione non valida o scaduta. Effettua il login.", "danger")
        return redirect(url_for("auth.login"))

    current_time = time.time()
    otp_time = session.get('otp_time', 0)
    
    if 'otp' not in session or (current_time - otp_time) > 300:
        nuovo_otp = str(random.randint(100000, 999999))
        session['otp'] = nuovo_otp
        session['otp_time'] = current_time
        session['otp_attempts'] = 0
        
        utente = User.query.get(pending_user_id)
        print("\n" + "="*60)
        print(f"🔐 [DEV MODE - SIMULAZIONE OTP 2FA]")
        print(f"Utente: {utente.email} (Ruolo: {utente.role})")
        print(f"Codice OTP: {nuovo_otp}")
        print("="*60 + "\n")
        flash("Ti abbiamo inviato un codice OTP a 6 cifre via email. [DEV MODE: Guarda il terminale]", "info")

    if request.method == "POST":
        if (time.time() - session.get('otp_time', 0)) > 300:
            session.pop('pending_user_id', None)
            flash("Il codice OTP è scaduto. Effettua un nuovo login.", "danger")
            return redirect(url_for("auth.login"))

        user_otp = request.form.get("otp", "").strip()

        if user_otp == session.get('otp'):
            utente = User.query.get(pending_user_id)
            remember = session.get('pending_remember', False)
            for key in ['pending_user_id', 'otp', 'otp_time', 'otp_attempts', 'pending_remember']:
                session.pop(key, None)
            login_user(utente, remember=remember)
            return redirect_to_dashboard(utente)
        else:
            session['otp_attempts'] = session.get('otp_attempts', 0) + 1
            tentativi_rimasti = 3 - session['otp_attempts']
            if session['otp_attempts'] >= 3:
                session.pop('pending_user_id', None)
                flash("Troppi tentativi falliti. Per sicurezza, il login è stato bloccato.", "danger")
                return redirect(url_for("auth.login"))
            else:
                flash(f"Codice errato. Hai ancora {tentativi_rimasti} tentativi.", "danger")

    return render_template("verify_otp.html")

@auth_bp.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():
    if current_user.is_authenticated:
        return redirect_to_dashboard(current_user)
    
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = User.query.filter_by(email=email).first()
        
        if user:
            s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
            token = s.dumps(user.email, salt='reset-password-salt')
            reset_url = url_for('auth.reset_password', token=token, _external=True)
            print("\n" + "="*60)
            print(f"📧 [DEV MODE - SIMULAZIONE EMAIL]")
            print(f"Clicca su questo link per resettare la password: \n{reset_url}")
            print("="*60 + "\n")
            flash("Richiesta ricevuta. [DEV MODE: Controlla il terminale di Python]", "info")
        else:
            flash("Se l'email è registrata, riceverai a breve le istruzioni.", "info")
        return redirect(url_for('auth.login'))
        
    return render_template("forgot_password.html")

@auth_bp.route("/reset_password/<token>", methods=["GET", "POST"])
def reset_password(token):
    if current_user.is_authenticated:
        return redirect_to_dashboard(current_user)
    
    s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    try:
        email = s.loads(token, salt='reset-password-salt', max_age=900)
    except Exception:
        flash("Il link di recupero non è valido o è scaduto. Effettua una nuova richiesta.", "danger")
        return redirect(url_for('auth.forgot_password'))
        
    if request.method == "POST":
        password = request.form.get("password")
        conferma = request.form.get("conferma_password")
        
        if not password or password != conferma:
            flash("Le password non coincidono o sono vuote.", "danger")
            return redirect(url_for('auth.reset_password', token=token))

        if not check_password_complexity(password):
            flash("La password deve contenere almeno 8 caratteri, una maiuscola, un numero e un carattere speciale.", "danger")
            return redirect(url_for('auth.reset_password', token=token))
            
        user = User.query.filter_by(email=email).first()
        if user:
            user.password_hash = generate_password_hash(password)
            db.session.commit()
            flash("La tua password è stata aggiornata con successo. Ora puoi accedere.", "success")
            return redirect(url_for('auth.login'))
        else:
            flash("Errore durante l'aggiornamento. Utente non trovato.", "danger")
            return redirect(url_for('auth.login'))
            
    return render_template("reset_password.html", token=token)

@auth_bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        # Dati anagrafici base
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        new_password = request.form.get("new_password", "")
        
        # Nuovi campi opzionali
        birth_date_str = request.form.get("birth_date", "").strip()
        personal_phone = request.form.get("personal_phone", "").strip() or None
        street = request.form.get("street", "").strip() or None
        city = request.form.get("city", "").strip() or None
        province = request.form.get("province", "").strip().upper() or None
        zip_code_str = request.form.get("zip_code", "").strip()

        if not first_name or not last_name or not email:
            flash("Nome, cognome ed email sono campi obbligatori.", "danger")
            return redirect(url_for("auth.settings"))

        try:
            # Validazione CAP
            zip_code = None
            if zip_code_str:
                if not zip_code_str.isdigit() or len(zip_code_str) != 5:
                    flash("Il CAP deve contenere esattamente 5 cifre numeriche.", "danger")
                    return redirect(url_for("auth.settings"))
                zip_code = int(zip_code_str)

            # Validazione Data di nascita
            birth_date = current_user.birth_date
            if birth_date_str:
                birth_date = datetime.strptime(birth_date_str, "%Y-%m-%d").date()

            # Controllo Email duplicata
            if email != current_user.email:
                existing_user = User.query.filter_by(email=email).first()
                if existing_user:
                    flash("Questa email è già in uso da un altro account.", "danger")
                    return redirect(url_for("auth.settings"))
            
            # Aggiornamento dati su DB
            current_user.first_name = first_name
            current_user.last_name = last_name
            current_user.email = email
            current_user.birth_date = birth_date
            current_user.personal_phone = personal_phone
            current_user.street = street
            current_user.city = city
            current_user.province = province
            current_user.zip_code = zip_code
            
            if new_password:
                if not check_password_complexity(new_password):
                    flash("La nuova password non rispetta i requisiti di sicurezza.", "danger")
                    return redirect(url_for("auth.settings"))
                current_user.password_hash = generate_password_hash(new_password)

            db.session.commit()
            flash("Profilo aggiornato con successo!", "success")
            
        except ValueError:
            db.session.rollback()
            flash("Formato della data di nascita non valido.", "danger")
        except Exception as e:
            db.session.rollback()
            traceback.print_exc()
            flash("Errore durante il salvataggio dei dati. Riprova più tardi.", "danger")

        return redirect(url_for("auth.settings"))

    return render_template("settings.html")

@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    session.pop('_flashes', None)
    flash("Disconnessione effettuata.", "info")
    return redirect(url_for("index"))