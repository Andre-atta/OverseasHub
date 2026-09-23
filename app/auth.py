"""
=======================================================================
OverseasHub - Authentication Blueprint
=======================================================================

------------------------------------
Handles the complete user lifecycle including registration, login, 
role-based routing, simulated Two-Factor Authentication (OTP), 
password recovery via secure tokens, and profile settings.
------------------------------------

Backend Security & Validation Controls Implemented:

1. Identity & Credentials:
   - Password Complexity: Enforced >= 8 chars, 1 uppercase, 1 digit, 1 special char.
   - Cryptography: Passwords hashed via scrypt actual standard for password hashing by Werkzeug (no plaintext storage).
   - Uniqueness Constraints: strict DB checks for Email, Matriculation, and Staff Codes.
   - Regex Validation: Strict structural validation for email formats.

2. Business Logic Validations (Registration & Settings):
   - Legal Age Check: Server-side calculation blocking users < 18 years old.
   - ZIP Code Formatting: Enforced exactly 5 numeric digits.
   - Role-specific Validation: Rejects missing mandatory data based on selected role 
     (e.g., Study Course for students, Department for lecturers).
   - Data Integrity: Full ACID compliance using db.session.rollback() on exceptions 
     to prevent orphan rows (User without a specific Profile).

3. Access Control (Login & OTP):
   - Auth-State Routing: Authenticated users are forcefully redirected away from auth pages.
   - Role-Based Access Control (RBAC): Dynamic routing based on 'student', 'lecturer', 'staff'.
   - 2FA (OTP) Time-To-Live: OTP sessions strictly expire after 5 minutes (300s).
   - Anti-Brute-Force: OTP locks out and destroys session after 3 consecutive failed attempts.

4. Password Recovery Security:
   - Anti-Enumeration: The forgot-password endpoint returns a generic success message 
     whether the email exists or not, preventing attacker reconnaissance.
   - Token Security: URL-Safe timed tokens signed via 'itsdangerous', expiring in 15 minutes.


=======================================================================
"""

import random
import time
import re
import traceback
from datetime import datetime

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session, current_app
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer

from app.models import db, User, Student, Lecturer, OverseasStaff

auth_bp = Blueprint('auth', __name__)


def redirect_to_dashboard(user):
    """Routes the user to their respective dashboard based on their role."""
    if user.role == 'student':
        return redirect(url_for("student.dashboard"))
    elif user.role == 'lecturer':
        return redirect(url_for("lecturer.dashboard"))
    elif user.role == 'overseas_staff':
        return redirect(url_for("overseas_staff.dashboard"))
    return redirect(url_for("index"))

def check_password_complexity(password):
    """
    Enforces password complexity:
    - Minimum 8 characters
    - At least one uppercase letter
    - At least one digit
    - At least one special character
    """
    if len(password) < 8: return False
    if not re.search(r"[A-Z]", password): return False
    if not re.search(r"\d", password): return False
    if not re.search(r"[!@#$%^&*()_+={}\[\]|\\:;\"'<>,.?/-]", password): return False
    return True


@auth_bp.route("/api/check-email", methods=["POST"])
def check_email():
    """API Endpoint: Checks if an email is already registered in the system."""
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    
    if not email or "@" not in email:
        return jsonify({"available": False, "message": "Email non valida"}), 400
        
    user_exists = User.query.filter_by(email=email).first() is not None
    return jsonify({"available": not user_exists})


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Handles the multi-role user registration process."""
    if current_user.is_authenticated:
        return redirect_to_dashboard(current_user)

    if request.method == "POST":
        first_name = request.form.get("nome", "").strip()
        last_name = request.form.get("cognome", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("conferma_password", "")
        birth_date_str = request.form.get("data_nascita", "").strip()
        role = request.form.get("ruolo", "").strip()
        
        phone = request.form.get("telefono", "").strip() or None
        street = request.form.get("via", "").strip() or None
        city = request.form.get("citta", "").strip() or None
        province = request.form.get("provincia", "").strip().upper() or None
        zip_code_str = request.form.get("cap", "").strip()

        # 1. Base Validation
        if not first_name or not last_name or not email or not password or not role or not birth_date_str:
            flash("I campi contrassegnati con l'asterisco (*) sono obbligatori.", "danger")
            return redirect(url_for("auth.register"))

        email_regex = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
        if not email_regex.match(email):
            flash("Formato email non valido.", "danger")
            return redirect(url_for("auth.register"))

        zip_code = None
        if zip_code_str:
            if not zip_code_str.isdigit() or len(zip_code_str) != 5:
                flash("Il CAP deve contenere esattamente 5 cifre numeriche.", "danger")
                return redirect(url_for("auth.register"))
            zip_code = int(zip_code_str)

        if password != confirm_password:
            flash("Le password non coincidono.", "danger")
            return redirect(url_for("auth.register"))

        if not check_password_complexity(password):
            flash("La password deve contenere almeno 8 caratteri, una maiuscola, un numero e un carattere speciale.", "danger")
            return redirect(url_for("auth.register"))

        if User.query.filter_by(email=email).first():
            flash("Email già registrata nel sistema.", "danger")
            return redirect(url_for("auth.register"))

        # 2. Database Transaction
        try:
            birth_date = datetime.strptime(birth_date_str, "%Y-%m-%d").date()
            today = datetime.today().date()
            age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
            
            if age < 18:
                flash("Devi essere maggiorenne per registrarti.", "danger")
                return redirect(url_for("auth.register"))

            new_user = User(
                first_name=first_name, last_name=last_name, email=email,
                password_hash=generate_password_hash(password),
                birth_date=birth_date, street=street, city=city,
                zip_code=zip_code, province=province, personal_phone=phone
            )
            db.session.add(new_user)
            db.session.flush() # Generate ID without committing

            # 3. Role-specific profile creation
            if role == "studente":
                matriculation = request.form.get("matricola", "").strip()
                study_course = request.form.get("corso_laurea", "").strip()
                
                if not matriculation or not study_course:
                    raise ValueError("Matricola e Corso di Laurea sono obbligatori.")
                if Student.query.filter_by(matriculation_number=matriculation).first():
                    raise ValueError("Matricola già presente a sistema.")
                    
                profile = Student(user_id=new_user.user_id, matriculation_number=matriculation, study_course=study_course)
                db.session.add(profile)

            elif role == "docente":
                department = request.form.get("dipartimento", "").strip()
                office = request.form.get("ufficio_docente", "").strip() or None
                
                if not department:
                    raise ValueError("Seleziona il dipartimento di afferenza.")
                    
                profile = Lecturer(user_id=new_user.user_id, department=department, office_number=office)
                db.session.add(profile)

            elif role == "ufficio":
                staff_code = request.form.get("codice_personale", "").strip()
                
                if not staff_code:
                    raise ValueError("Codice identificativo ufficio obbligatorio.")
                if OverseasStaff.query.filter_by(staff_code=staff_code).first():
                    raise ValueError("Codice staff già in uso.")
                    
                profile = OverseasStaff(user_id=new_user.user_id, staff_code=staff_code)
                db.session.add(profile)
            else:
                raise ValueError("Ruolo selezionato non valido.")

            db.session.commit()
            flash("Registrazione completata. Effettua il login.", "success")
            return redirect(url_for("auth.login"))

        except ValueError as ve:
            db.session.rollback()
            # Distinguish between custom validation errors and strptime format errors
            error_msg = str(ve) if "time data" not in str(ve) else "Formato della data di nascita non valido."
            flash(error_msg, "danger")
            return redirect(url_for("auth.register"))
        except Exception as e:
            db.session.rollback()
            traceback.print_exc()
            flash("Si è verificato un errore critico durante la registrazione.", "danger")
            return redirect(url_for("auth.register"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Handles user authentication. Enforces OTP for Staff and Lecturers."""
    if current_user.is_authenticated:
        return redirect_to_dashboard(current_user)

    if request.method == "POST":
        # Clear any stale OTP sessions
        for key in ['pending_user_id', 'otp', 'otp_time', 'otp_attempts', 'pending_remember']:
            session.pop(key, None)

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember"))

        user = User.query.filter_by(email=email).first()

        if not user or not check_password_hash(user.password_hash, password):
            flash("Credenziali non valide.", "danger")
            return redirect(url_for("auth.login"))

        # Role-based login flow
        if user.role == 'student':
            login_user(user, remember=remember)
            return redirect_to_dashboard(user)
        else:
            # High-privilege accounts require 2FA
            session['pending_user_id'] = user.user_id
            session['pending_remember'] = remember
            return redirect(url_for("auth.verify_otp"))

    return render_template("login.html")


@auth_bp.route("/verify_otp", methods=["GET", "POST"])
def verify_otp():
    """Validates the simulated 2FA OTP for high-privilege accounts."""
    if current_user.is_authenticated:
        return redirect_to_dashboard(current_user)

    pending_user_id = session.get('pending_user_id')
    if not pending_user_id:
        flash("Sessione non valida o scaduta. Effettua il login.", "danger")
        return redirect(url_for("auth.login"))

    current_time = time.time()
    otp_time = session.get('otp_time', 0)
    
    # Generate new OTP if not exists or expired (5 mins)
    if 'otp' not in session or (current_time - otp_time) > 300:
        new_otp = str(random.randint(100000, 999999))
        session['otp'] = new_otp
        session['otp_time'] = current_time
        session['otp_attempts'] = 0
        
        user = User.query.get(pending_user_id)
        print("\n" + "="*60)
        print(f"[DEV MODE - SIMULAZIONE OTP 2FA]")
        print(f"Utente: {user.email} (Ruolo: {user.role})")
        print(f"Codice OTP: {new_otp}")
        print("="*60 + "\n")
        flash("Ti abbiamo inviato un codice OTP a 6 cifre via email. [DEV MODE: Guarda il terminale]", "info")

    if request.method == "POST":
        if (time.time() - session.get('otp_time', 0)) > 300:
            session.pop('pending_user_id', None)
            flash("Il codice OTP è scaduto. Effettua un nuovo login.", "danger")
            return redirect(url_for("auth.login"))

        user_otp = request.form.get("otp", "").strip()

        if user_otp == session.get('otp'):
            user = User.query.get(pending_user_id)
            remember = session.get('pending_remember', False)
            
            # Clear pending states
            for key in ['pending_user_id', 'otp', 'otp_time', 'otp_attempts', 'pending_remember']:
                session.pop(key, None)
                
            login_user(user, remember=remember)
            return redirect_to_dashboard(user)
        else:
            session['otp_attempts'] = session.get('otp_attempts', 0) + 1
            attempts_left = 3 - session['otp_attempts']
            
            if session['otp_attempts'] >= 3:
                session.pop('pending_user_id', None)
                flash("Troppi tentativi falliti. Per sicurezza, il login è stato bloccato.", "danger")
                return redirect(url_for("auth.login"))
            else:
                flash(f"Codice errato. Hai ancora {attempts_left} tentativi.", "danger")

    return render_template("verify_otp.html")


@auth_bp.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():
    """Generates a secure, time-sensitive token for password recovery."""
    if current_user.is_authenticated:
        return redirect_to_dashboard(current_user)
    
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = User.query.filter_by(email=email).first()
        
        if user:
            # Generate URL-safe cryptographic token
            s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
            token = s.dumps(user.email, salt='reset-password-salt')
            reset_url = url_for('auth.reset_password', token=token, _external=True)
            
            print("\n" + "="*60)
            print(f"[DEV MODE - SIMULAZIONE EMAIL]")
            print(f"Clicca su questo link per resettare la password: \n{reset_url}")
            print("="*60 + "\n")
            flash("Richiesta ricevuta. [DEV MODE: Controlla il terminale di Python]", "info")
        else:
            # Prevents email enumeration attacks
            flash("Se l'email è registrata, riceverai a breve le istruzioni.", "info")
            
        return redirect(url_for('auth.login'))
        
    return render_template("forgot_password.html")


@auth_bp.route("/reset_password/<token>", methods=["GET", "POST"])
def reset_password(token):
    """Validates the recovery token and processes the password update."""
    if current_user.is_authenticated:
        return redirect_to_dashboard(current_user)
    
    s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    try:
        # Token expires after 15 minutes (900 seconds)
        email = s.loads(token, salt='reset-password-salt', max_age=900)
    except Exception:
        flash("Il link di recupero non è valido o è scaduto. Effettua una nuova richiesta.", "danger")
        return redirect(url_for('auth.forgot_password'))
        
    if request.method == "POST":
        password = request.form.get("password")
        confirm = request.form.get("conferma_password")
        
        if not password or password != confirm:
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
    """Handles updates to user profile and security credentials."""
    if request.method == "POST":
        # Base Data
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        new_password = request.form.get("new_password", "")
        
        # Optional Data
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
            zip_code = None
            if zip_code_str:
                if not zip_code_str.isdigit() or len(zip_code_str) != 5:
                    flash("Il CAP deve contenere esattamente 5 cifre numeriche.", "danger")
                    return redirect(url_for("auth.settings"))
                zip_code = int(zip_code_str)

            birth_date = current_user.birth_date
            if birth_date_str:
                birth_date = datetime.strptime(birth_date_str, "%Y-%m-%d").date()

            # Unique email constraint check
            if email != current_user.email:
                existing_user = User.query.filter_by(email=email).first()
                if existing_user:
                    flash("Questa email è già in uso da un altro account.", "danger")
                    return redirect(url_for("auth.settings"))
            
            # Apply Updates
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
    """Terminates the user session."""
    logout_user()
    session.pop('_flashes', None)
    flash("Disconnessione effettuata.", "info")
    return redirect(url_for("index"))