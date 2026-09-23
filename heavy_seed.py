"""
=======================================================================
OverseasHub - Heavy Database Seeding Script (Testing Environment)
=======================================================================
WARNING: THIS SCRIPT DROPS ALL TABLES AND DESTROYS ALL EXISTING DATA.

This script populates the database with:
- 3 Overseas Staff members (overseas1@unive.it ... overseas3@unive.it)
- 7 Lecturers (docente1@unive.it ... docente7@unive.it)
- 35 Students (studente1@unive.it ... studente35@unive.it)
- 16 Host Institutions

- ~50 Mobility Applications distributed across all valid active statuses
- Strict Chronological Logic to prevent any overlapping dates/periods.
=======================================================================
"""

import sys
import random
from datetime import date, timedelta
from werkzeug.security import generate_password_hash
from sqlalchemy.exc import SQLAlchemyError
"""
=======================================================================
OverseasHub - Heavy Database Seeding Script (Testing Environment)
=======================================================================
WARNING: THIS SCRIPT DROPS ALL TABLES AND DESTROYS ALL EXISTING DATA.

This script populates the database with:
- 3 Overseas Staff members
- 7 Lecturers
- 35 Students
- 16 Host Institutions
- ~50 Mobility Applications distributed across all valid active statuses
- Strict Chronological Logic to prevent any overlapping dates/periods.
=======================================================================
"""

import sys
import random
from datetime import date, timedelta
from werkzeug.security import generate_password_hash
from sqlalchemy.exc import SQLAlchemyError

from app import create_app
from app.models import (
    db, User, Student, Lecturer, OverseasStaff, HostInstitution,
    MobilityApplication, Document, MappedExam
)


random.seed(42)

# --- FAKE PERSONAL DATA ---
FIRST_NAMES_M = ["Andrea", "Marco", "Luca", "Matteo", "Alessandro", "Davide", "Lorenzo", "Simone", "Giacomo", "Paolo"]
FIRST_NAMES_F = ["Giulia", "Chiara", "Martina", "Sara", "Francesca", "Alice", "Elena", "Silvia", "Laura", "Federica"]
LAST_NAMES = ["Rossi", "Russo", "Ferrari", "Esposito", "Bianchi", "Romano", "Colombo", "Ricci", "Marino", "Greco", "Gallo", "Conti", "Costa", "Giordano", "Rizzo", "Lombardi", "Moretti"]
CITIES = ["Venezia", "Mestre", "Padova", "Treviso", "Verona", "Vicenza", "Milano", "Roma", "Bologna"]
STREETS = ["Via Roma 1", "Piazza San Marco 42", "Corso del Popolo 12", "Via Garibaldi 15", "Viale della Libertà 99", "Dorsoduro 3246", "Cannaregio 1024"]

# --- REAL UNIVERSITY CATALOGS ---
DEPTS = [
    "Dipartimento di Economia (DEC)", "Dipartimento di Filosofia e Beni Culturali (DFBC)",
    "Dipartimento di Management", "Dipartimento di Scienze Ambientali, Informatica e Statistica (DAIS)",
    "Dipartimento di Scienze Molecolari e Nanosistemi (DSMN)", "Dipartimento di Studi Linguistici e Culturali Comparati (DSLCC)",
    "Dipartimento di Studi sull'Asia e sull'Africa Mediterranea (DSAAM)", "Dipartimento di Studi Umanistici (DSU)"
]

COURSES = [
    "Informatica", "Economia Aziendale", "Lingue, Civiltà e Scienze del Linguaggio", 
    "Lettere", "Filosofia", "Conservazione e Gestione dei Beni e delle Attività Culturali", 
    "Chimica e Tecnologie Sostenibili", "Scienze Ambientali", "Digital Management", "Data Science"
]

EXAMS_CATALOG = [
    { "study_course": "Informatica", "local_code": "CT0440", "local_title": "Sistemi Distribuiti", "local_credits": 6 },
    { "study_course": "Informatica", "local_code": "CT0111", "local_title": "Programmazione Orientata agli Oggetti", "local_credits": 9 },
    { "study_course": "Informatica", "local_code": "CT0222", "local_title": "Basi di Dati", "local_credits": 6 },
    { "study_course": "Economia Aziendale", "local_code": "EM1011", "local_title": "Economia Aziendale", "local_credits": 9 },
    { "study_course": "Economia Aziendale", "local_code": "EM1022", "local_title": "Microeconomia", "local_credits": 9 },
    { "study_course": "Lingue, Civiltà e Scienze del Linguaggio", "local_code": "LT0111", "local_title": "Lingua Inglese 1", "local_credits": 12 },
    { "study_course": "Lettere", "local_code": "FT0111", "local_title": "Letteratura Italiana", "local_credits": 12 },
    { "study_course": "Filosofia", "local_code": "FT1111", "local_title": "Storia della Filosofia Antica", "local_credits": 12 },
    { "study_course": "Conservazione e Gestione dei Beni e delle Attività Culturali", "local_code": "FT2111", "local_title": "Museologia", "local_credits": 6 },
    { "study_course": "Chimica e Tecnologie Sostenibili", "local_code": "CM0111", "local_title": "Chimica Generale e Inorganica", "local_credits": 12 },
    { "study_course": "Scienze Ambientali", "local_code": "DA0111", "local_title": "Ecologia", "local_credits": 9 },
    { "study_course": "Digital Management", "local_code": "EM2111", "local_title": "Introduzione al Digital Management", "local_credits": 6 },
    { "study_course": "Data Science", "local_code": "CT3111", "local_title": "Fondamenti di Data Science", "local_credits": 6 },
    { "study_course": "Data Science", "local_code": "CT3222", "local_title": "Big Data Analytics", "local_credits": 9 }
]

HISTORY_PROFILES = [
    [("2025/2026", "FirstSemester")],
    [("2026/2027", "FullYear")],
    [("2025/2026", "FirstSemester"), ("2025/2026", "SecondSemester")],
    [("2025/2026", "SecondSemester"), ("2026/2027", "FirstSemester")],
    [("2025/2026", "FullYear"), ("2027/2028", "FirstSemester")]
]

def generate_coherent_dates(academic_year, expected_period):
    """
    Genera date di arrivo e rientro.
    FIX 3: Le date sono ora matematicamente separate. Il primo semestre finisce
    tassativamente entro Gennaio. Il secondo inizia tassativamente a Febbraio.
    Nessun overlap possibile.
    """
    start_year = int(academic_year.split('/')[0])
    
    if expected_period == 'FirstSemester':
        arr_date = date(start_year, 8, random.randint(15, 28))
        ret_date = date(start_year + 1, 1, random.randint(10, 28)) # FIX: Ritorno a Gennaio
    elif expected_period == 'SecondSemester':
        arr_date = date(start_year + 1, 2, random.randint(5, 20))  # FIX: Partenza a Febbraio
        ret_date = date(start_year + 1, 7, random.randint(10, 30))
    else: 
        arr_date = date(start_year, 8, random.randint(15, 28))
        ret_date = date(start_year + 1, 7, random.randint(10, 30))
        
    return arr_date, ret_date

def random_date(start_year, end_year):
    start = date(start_year, 1, 1)
    end = date(end_year, 12, 31)
    return start + timedelta(days=random.randint(0, (end - start).days))

def generate_full_user(role_prefix, index, password_hash):
    is_male = random.choice([True, False])
    first_name = random.choice(FIRST_NAMES_M) if is_male else random.choice(FIRST_NAMES_F)
    last_name = random.choice(LAST_NAMES)
    
    email = f"{role_prefix}{index}@unive.it"
    birth = random_date(1998, 2003) if role_prefix == 'studente' else random_date(1960, 1985)
    
    user = User(
        email=email, 
        password_hash=password_hash,
        first_name=first_name, 
        last_name=last_name,
        birth_date=birth, 
        street=random.choice(STREETS),
        city=random.choice(CITIES), 
        zip_code=random.randint(10000, 90000),
        province="IT", 
        personal_phone=f"+39333{random.randint(1000000, 9999999)}"
    )
    db.session.add(user)
    db.session.flush()
    return user

def populate_database():
    app = create_app()

    with app.app_context():
        print("="*60)
        print("[WARNING] COMMENCING HEAVY SEED - DROPPING ALL TABLES")
        print("="*60)
        
        try:
            db.drop_all()
            db.create_all()
            hashed_pwd = generate_password_hash("Password123!")

            print("[INFO] Generating 3 Overseas Staff members...")
            for i in range(1, 4):
                u = generate_full_user('overseas', i, hashed_pwd)
                db.session.add(OverseasStaff(user_id=u.user_id, staff_code=f"STAFF_OVR_0{i}"))

            print("[INFO] Generating 7 Lecturers...")
            lecturer_ids = []
            for i in range(1, 8):
                u = generate_full_user('docente', i, hashed_pwd)
                lec = Lecturer(user_id=u.user_id, department=random.choice(DEPTS), office_number=f"Uff. {random.randint(10, 500)}")
                db.session.add(lec)
                db.session.flush()
                lecturer_ids.append(lec.user_id)

            print("[INFO] Generating 35 Students...")
            students_map = {}
            generated_matriculas = set() # FIX 4: Set per evitare collisioni UNIQUE
            
            for i in range(1, 36):
                u = generate_full_user('studente', i, hashed_pwd)
                selected_course = random.choice(COURSES)
                
                # FIX 4: Generazione matricola sicura (Garantisce unicità)
                while True:
                    mat_num = f"89{random.randint(1000, 9999)}"
                    if mat_num not in generated_matriculas:
                        generated_matriculas.add(mat_num)
                        break

                stu = Student(user_id=u.user_id, matriculation_number=mat_num, study_course=selected_course)
                db.session.add(stu)
                db.session.flush()
                students_map[stu.user_id] = selected_course

            print("[INFO] Provisioning all 16 Host Institutions...")
            institutions_data = [
                ("Massachusetts Institute of Technology (MIT)", "United States", "Cambridge", 42.3601, -71.0942, "https://web.mit.edu/", "/static/images/logo/1.png"),
                ("Imperial College London", "United Kingdom", "London", 51.4988, -0.1749, "https://www.imperial.ac.uk/", "/static/images/logo/2.png"),
                ("Stanford University", "United States", "Stanford", 37.4275, -122.1697, "https://www.stanford.edu/", "/static/images/logo/3.png"),
                ("ETH Zurich", "Switzerland", "Zürich", 47.3763, 8.5481, "https://ethz.ch/de.html", "/static/images/logo/4.png"),
                ("The University of Hong Kong", "Hong Kong SAR", "Hong Kong", 22.2830, 114.1371, "https://www.hku.hk/en", "/static/images/logo/5.png"),
                ("The University of Sydney", "Australia", "Sydney", -33.8886, 151.1873, "https://www.sydney.edu.au/", "/static/images/logo/6.png"),
                ("McGill University", "Canada", "Montreal", 45.5048, -73.5772, "https://www.mcgill.ca/", "/static/images/logo/7.png"),
                ("Institut Polytechnique de Paris", "France", "Paris", 48.7131, 2.2100, "https://www.ip-paris.fr/", "/static/images/logo/8.png"),
                ("UCLA", "United States", "Los Angeles", 34.0689, -118.4452, "https://www.ucla.edu/", "/static/images/logo/9.png"),
                ("Korea University", "South Korea", "Seoul", 37.5894, 127.0324, "https://www.korea.ac.kr/", "/static/images/logo/10.png"),
                ("New York University (NYU)", "United States", "New York City", 40.7295, -73.9965, "https://www.nyu.edu/", "/static/images/logo/11.png"),
                ("KFUPM", "Saudi Arabia", "Dhahran", 26.3128, 50.1444, "https://www.kfupm.edu.sa/", "/static/images/logo/12.png"),
                ("Kyoto University", "Japan", "Kyoto", 35.0262, 135.7808, "https://www.kyoto-u.ac.jp/en", "/static/images/logo/13.png"),
                ("Universidad de Buenos Aires (UBA)", "Argentina", "Buenos Aires", -34.5997, -58.3731, "https://www.uba.ar/", "/static/images/logo/14.png"),
                ("Boston University", "United States", "Boston", 42.3505, -71.1054, "https://www.bu.edu/", "/static/images/logo/15.png"),
                ("IIT Bombay", "India", "Mumbai", 19.1334, 72.9133, "https://www.iitb.ac.in/", "/static/images/logo/16.png")
            ]
            inst_ids = []
            for d in institutions_data:
                inst = HostInstitution(institution_name=d[0], country=d[1], city=d[2], latitude=d[3], longitude=d[4], website=d[5], university_logo=d[6])
                db.session.add(inst)
                db.session.flush()
                inst_ids.append(inst.institution_id)

            print("[INFO] Generating Mobility Applications...")
            statuses = ['Draft', 'WaitingProf', 'WaitingOffice', 'PreDepartureOK', 'InMobility', 'MobilityModificationPending', 'Returned', 'WaitingProfRecognition', 'WaitingOfficeRecognition', 'Closed']
            
            # FIX 1: L'esame è 'Approved' da quando l'Ufficio dà l'ok alla partenza in poi.
            approved_states = ['PreDepartureOK', 'InMobility', 'MobilityModificationPending', 'Returned', 'WaitingProfRecognition', 'WaitingOfficeRecognition', 'Closed']

            for stu_id, stu_course in students_map.items():
                valid_exams = [e for e in EXAMS_CATALOG if e['study_course'] == stu_course]
                profile = random.choice(HISTORY_PROFILES)
                
                for academic_year, period in profile:
                    status = random.choice(statuses)
                    arr_date, ret_date = generate_coherent_dates(academic_year, period)
                    
                    app = MobilityApplication(
                        student_id=stu_id, lecturer_id=random.choice(lecturer_ids), institution_id=random.choice(inst_ids),
                        academic_year=academic_year, expected_period=period, application_status=status,
                        arrival_date=arr_date, return_date=ret_date, notes="Dati autogenerati dal Seeder."
                    )
                    db.session.add(app)
                    db.session.flush()

                    num_exams = min(random.randint(1, 3), len(valid_exams))
                    if num_exams > 0:
                        chosen_exams = random.sample(valid_exams, num_exams)
                        for exam_data in chosen_exams:
                            has_grade = status in ['WaitingProfRecognition', 'WaitingOfficeRecognition', 'Closed']
                            grade = str(random.randint(18, 30)) if has_grade else None
                            honors = (grade == "30" and random.choice([True, False])) if has_grade else False
                            ex_date = arr_date + timedelta(days=random.randint(30, 100)) if has_grade else None
                            
                            # FIX 1 applicato qui
                            exam_status = 'Approved' if status in approved_states else 'Pending'

                            mx = MappedExam(
                                application_id=app.application_id,
                                foreign_code=f"F{random.randint(100,999)}", foreign_title=exam_data['local_title'], foreign_credits=exam_data['local_credits'],
                                local_code=exam_data['local_code'], local_title=exam_data['local_title'], local_credits=exam_data['local_credits'],
                                grade=grade, honors=honors, exam_date=ex_date,
                                status=exam_status
                            )
                            db.session.add(mx)

                    if status != 'Draft':
                        doc_la = Document(application_id=app.application_id, type='LA', file_url="#", upload_date=arr_date - timedelta(days=60), approval_status='Approved' if status not in ['WaitingProf', 'WaitingOffice'] else 'Pending')
                        db.session.add(doc_la)
                    
                    if status == 'MobilityModificationPending':
                        # FIX 2: Usa 'LA' invece di 'LAModification' per coerenza col workflow attuale
                        doc_mod = Document(application_id=app.application_id, type='LA', file_url="#", upload_date=arr_date + timedelta(days=20), approval_status='Pending')
                        db.session.add(doc_mod)

                    if status in ['Returned', 'WaitingProfRecognition', 'WaitingOfficeRecognition', 'Closed']:
                        doc_tr = Document(application_id=app.application_id, type='Transcript', file_url="#", upload_date=ret_date + timedelta(days=5), approval_status='Approved' if status == 'Closed' else 'Pending')
                        db.session.add(doc_tr)

            db.session.commit()
            print("\n" + "="*60)
            print("[SUCCESS] HEAVY SEED COMPLETED SUCCESSFULY.")
            print("Accedi con:")
            print(" - Studenti : studente1@unive.it ... studente35@unive.it")
            print(" - Docenti  : docente1@unive.it ... docente7@unive.it")
            print(" - Staff    : overseas1@unive.it ... overseas3@unive.it")
            print("Password per tutti: Password123!")
            print("="*60)

        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"\n[CRITICAL ERROR] Failed to seed database: {str(e)}\n")
            sys.exit(1)

if __name__ == '__main__':
    populate_database()
from app import create_app
from app.models import (
    db, User, Student, Lecturer, OverseasStaff, HostInstitution,
    MobilityApplication, Document, MappedExam
)

# --- FAKE PERSONAL DATA ---
FIRST_NAMES_M = ["Andrea", "Marco", "Luca", "Matteo", "Alessandro", "Davide", "Lorenzo", "Simone", "Giacomo", "Paolo"]
FIRST_NAMES_F = ["Giulia", "Chiara", "Martina", "Sara", "Francesca", "Alice", "Elena", "Silvia", "Laura", "Federica"]
LAST_NAMES = ["Rossi", "Russo", "Ferrari", "Esposito", "Bianchi", "Romano", "Colombo", "Ricci", "Marino", "Greco", "Gallo", "Conti", "Costa", "Giordano", "Rizzo", "Lombardi", "Moretti"]
CITIES = ["Venezia", "Mestre", "Padova", "Treviso", "Verona", "Vicenza", "Milano", "Roma", "Bologna"]
STREETS = ["Via Roma 1", "Piazza San Marco 42", "Corso del Popolo 12", "Via Garibaldi 15", "Viale della Libertà 99", "Dorsoduro 3246", "Cannaregio 1024"]

# --- REAL UNIVERSITY CATALOGS ---
DEPTS = [
    "Dipartimento di Economia (DEC)", "Dipartimento di Filosofia e Beni Culturali (DFBC)",
    "Dipartimento di Management", "Dipartimento di Scienze Ambientali, Informatica e Statistica (DAIS)",
    "Dipartimento di Scienze Molecolari e Nanosistemi (DSMN)", "Dipartimento di Studi Linguistici e Culturali Comparati (DSLCC)",
    "Dipartimento di Studi sull'Asia e sull'Africa Mediterranea (DSAAM)", "Dipartimento di Studi Umanistici (DSU)"
]

COURSES = [
    "Informatica", "Economia Aziendale", "Lingue, Civiltà e Scienze del Linguaggio", 
    "Lettere", "Filosofia", "Conservazione e Gestione dei Beni e delle Attività Culturali", 
    "Chimica e Tecnologie Sostenibili", "Scienze Ambientali", "Digital Management", "Data Science"
]

EXAMS_CATALOG = [
    { "study_course": "Informatica", "local_code": "CT0440", "local_title": "Sistemi Distribuiti", "local_credits": 6 },
    { "study_course": "Informatica", "local_code": "CT0111", "local_title": "Programmazione Orientata agli Oggetti", "local_credits": 9 },
    { "study_course": "Informatica", "local_code": "CT0222", "local_title": "Basi di Dati", "local_credits": 6 },
    { "study_course": "Economia Aziendale", "local_code": "EM1011", "local_title": "Economia Aziendale", "local_credits": 9 },
    { "study_course": "Economia Aziendale", "local_code": "EM1022", "local_title": "Microeconomia", "local_credits": 9 },
    { "study_course": "Lingue, Civiltà e Scienze del Linguaggio", "local_code": "LT0111", "local_title": "Lingua Inglese 1", "local_credits": 12 },
    { "study_course": "Lettere", "local_code": "FT0111", "local_title": "Letteratura Italiana", "local_credits": 12 },
    { "study_course": "Filosofia", "local_code": "FT1111", "local_title": "Storia della Filosofia Antica", "local_credits": 12 },
    { "study_course": "Conservazione e Gestione dei Beni e delle Attività Culturali", "local_code": "FT2111", "local_title": "Museologia", "local_credits": 6 },
    { "study_course": "Chimica e Tecnologie Sostenibili", "local_code": "CM0111", "local_title": "Chimica Generale e Inorganica", "local_credits": 12 },
    { "study_course": "Scienze Ambientali", "local_code": "DA0111", "local_title": "Ecologia", "local_credits": 9 },
    { "study_course": "Digital Management", "local_code": "EM2111", "local_title": "Introduzione al Digital Management", "local_credits": 6 },
    { "study_course": "Data Science", "local_code": "CT3111", "local_title": "Fondamenti di Data Science", "local_credits": 6 },
    { "study_course": "Data Science", "local_code": "CT3222", "local_title": "Big Data Analytics", "local_credits": 9 }
]

# --- PROFILI STORICI SICURI (Non generano mai overlapping) ---
HISTORY_PROFILES = [
    [("2025/2026", "FirstSemester")],                                        # 1 Pratica singola
    [("2026/2027", "FullYear")],                                             # 1 Pratica lunga
    [("2025/2026", "FirstSemester"), ("2025/2026", "SecondSemester")],       # 2 Pratiche stesso anno
    [("2025/2026", "SecondSemester"), ("2026/2027", "FirstSemester")],       # 2 Pratiche anni vicini
    [("2025/2026", "FullYear"), ("2027/2028", "FirstSemester")]              # 2 Pratiche distanti
]

def generate_coherent_dates(academic_year, expected_period):
    """Genera date di arrivo e rientro matematicamente coerenti con il semestre."""
    start_year = int(academic_year.split('/')[0])
    
    if expected_period == 'FirstSemester':
        arr_date = date(start_year, 8, random.randint(15, 28))
        ret_date = date(start_year + 1, random.randint(1, 2), random.randint(10, 28))
    elif expected_period == 'SecondSemester':
        arr_date = date(start_year + 1, 2, random.randint(5, 20))
        ret_date = date(start_year + 1, 7, random.randint(10, 30))
    else: # FullYear
        arr_date = date(start_year, 8, random.randint(15, 28))
        ret_date = date(start_year + 1, 7, random.randint(10, 30))
        
    return arr_date, ret_date

def random_date(start_year, end_year):
    start = date(start_year, 1, 1)
    end = date(end_year, 12, 31)
    return start + timedelta(days=random.randint(0, (end - start).days))

def generate_full_user(role_prefix, index, password_hash):
    """Crea un utente compilando tutti i campi e applicando la nomenclatura mail esatta."""
    is_male = random.choice([True, False])
    first_name = random.choice(FIRST_NAMES_M) if is_male else random.choice(FIRST_NAMES_F)
    last_name = random.choice(LAST_NAMES)
    
    email = f"{role_prefix}{index}@unive.it"
    birth = random_date(1998, 2003) if role_prefix == 'studente' else random_date(1960, 1985)
    
    user = User(
        email=email, 
        password_hash=password_hash,
        first_name=first_name, 
        last_name=last_name,
        birth_date=birth, 
        street=random.choice(STREETS),
        city=random.choice(CITIES), 
        zip_code=random.randint(10000, 90000),
        province="IT", 
        personal_phone=f"+39333{random.randint(1000000, 9999999)}"
    )
    db.session.add(user)
    db.session.flush()
    return user

def populate_database():
    app = create_app()

    with app.app_context():
        print("="*60)
        print("[WARNING] COMMENCING HEAVY SEED - DROPPING ALL TABLES")
        print("="*60)
        
        try:
            db.drop_all()
            db.create_all()
            hashed_pwd = generate_password_hash("Password123!")

            # 1. GENERATE STAFF (overseas1@unive.it ... overseas3@unive.it)
            print("[INFO] Generating 3 Overseas Staff members...")
            for i in range(1, 4):
                u = generate_full_user('overseas', i, hashed_pwd)
                db.session.add(OverseasStaff(user_id=u.user_id, staff_code=f"STAFF_OVR_0{i}"))

            # 2. GENERATE LECTURERS (docente1@unive.it ... docente7@unive.it)
            print("[INFO] Generating 7 Lecturers...")
            lecturer_ids = []
            for i in range(1, 8):
                u = generate_full_user('docente', i, hashed_pwd)
                lec = Lecturer(user_id=u.user_id, department=random.choice(DEPTS), office_number=f"Uff. {random.randint(10, 500)}")
                db.session.add(lec)
                db.session.flush()
                lecturer_ids.append(lec.user_id)

            # 3. GENERATE STUDENTS (studente1@unive.it ... studente35@unive.it)
            print("[INFO] Generating 35 Students...")
            students_map = {}
            for i in range(1, 36):
                u = generate_full_user('studente', i, hashed_pwd)
                selected_course = random.choice(COURSES)
                stu = Student(user_id=u.user_id, matriculation_number=f"89{random.randint(1000, 9999)}", study_course=selected_course)
                db.session.add(stu)
                db.session.flush()
                students_map[stu.user_id] = selected_course

            # 4. INSTITUTIONS 
            print("[INFO] Provisioning all 16 Host Institutions...")
            institutions_data = [
                ("Massachusetts Institute of Technology (MIT)", "United States", "Cambridge", 42.3601, -71.0942, "https://web.mit.edu/", "/static/images/logo/1.png"),
                ("Imperial College London", "United Kingdom", "London", 51.4988, -0.1749, "https://www.imperial.ac.uk/", "/static/images/logo/2.png"),
                ("Stanford University", "United States", "Stanford", 37.4275, -122.1697, "https://www.stanford.edu/", "/static/images/logo/3.png"),
                ("ETH Zurich", "Switzerland", "Zürich", 47.3763, 8.5481, "https://ethz.ch/de.html", "/static/images/logo/4.png"),
                ("The University of Hong Kong", "Hong Kong SAR", "Hong Kong", 22.2830, 114.1371, "https://www.hku.hk/en", "/static/images/logo/5.png"),
                ("The University of Sydney", "Australia", "Sydney", -33.8886, 151.1873, "https://www.sydney.edu.au/", "/static/images/logo/6.png"),
                ("McGill University", "Canada", "Montreal", 45.5048, -73.5772, "https://www.mcgill.ca/", "/static/images/logo/7.png"),
                ("Institut Polytechnique de Paris", "France", "Paris", 48.7131, 2.2100, "https://www.ip-paris.fr/", "/static/images/logo/8.png"),
                ("UCLA", "United States", "Los Angeles", 34.0689, -118.4452, "https://www.ucla.edu/", "/static/images/logo/9.png"),
                ("Korea University", "South Korea", "Seoul", 37.5894, 127.0324, "https://www.korea.ac.kr/", "/static/images/logo/10.png"),
                ("New York University (NYU)", "United States", "New York City", 40.7295, -73.9965, "https://www.nyu.edu/", "/static/images/logo/11.png"),
                ("KFUPM", "Saudi Arabia", "Dhahran", 26.3128, 50.1444, "https://www.kfupm.edu.sa/", "/static/images/logo/12.png"),
                ("Kyoto University", "Japan", "Kyoto", 35.0262, 135.7808, "https://www.kyoto-u.ac.jp/en", "/static/images/logo/13.png"),
                ("Universidad de Buenos Aires (UBA)", "Argentina", "Buenos Aires", -34.5997, -58.3731, "https://www.uba.ar/", "/static/images/logo/14.png"),
                ("Boston University", "United States", "Boston", 42.3505, -71.1054, "https://www.bu.edu/", "/static/images/logo/15.png"),
                ("IIT Bombay", "India", "Mumbai", 19.1334, 72.9133, "https://www.iitb.ac.in/", "/static/images/logo/16.png")
            ]
            inst_ids = []
            for d in institutions_data:
                inst = HostInstitution(institution_name=d[0], country=d[1], city=d[2], latitude=d[3], longitude=d[4], website=d[5], university_logo=d[6])
                db.session.add(inst)
                db.session.flush()
                inst_ids.append(inst.institution_id)

            # 5. GENERATE APPS 
            print("[INFO] Generating Mobility Applications...")
            statuses = ['Draft', 'WaitingProf', 'WaitingOffice', 'PreDepartureOK', 'InMobility', 'MobilityModificationPending', 'Returned', 'WaitingProfRecognition', 'WaitingOfficeRecognition', 'Closed']
            
            for stu_id, stu_course in students_map.items():
                valid_exams = [e for e in EXAMS_CATALOG if e['study_course'] == stu_course]
                profile = random.choice(HISTORY_PROFILES)
                
                for academic_year, period in profile:
                    status = random.choice(statuses)
                    arr_date, ret_date = generate_coherent_dates(academic_year, period)
                    
                    app = MobilityApplication(
                        student_id=stu_id, lecturer_id=random.choice(lecturer_ids), institution_id=random.choice(inst_ids),
                        academic_year=academic_year, expected_period=period, application_status=status,
                        arrival_date=arr_date, return_date=ret_date, notes="Dati autogenerati dal Seeder."
                    )
                    db.session.add(app)
                    db.session.flush()

                    num_exams = min(random.randint(1, 3), len(valid_exams))
                    if num_exams > 0:
                        chosen_exams = random.sample(valid_exams, num_exams)
                        for exam_data in chosen_exams:
                            has_grade = status in ['WaitingProfRecognition', 'WaitingOfficeRecognition', 'Closed']
                            grade = str(random.randint(18, 30)) if has_grade else None
                            honors = (grade == "30" and random.choice([True, False])) if has_grade else False
                            ex_date = arr_date + timedelta(days=random.randint(30, 100)) if has_grade else None
                            
                            mx = MappedExam(
                                application_id=app.application_id,
                                foreign_code=f"F{random.randint(100,999)}", foreign_title=exam_data['local_title'], foreign_credits=exam_data['local_credits'],
                                local_code=exam_data['local_code'], local_title=exam_data['local_title'], local_credits=exam_data['local_credits'],
                                grade=grade, honors=honors, exam_date=ex_date,
                                status='Approved' if status == 'Closed' else 'Pending'
                            )
                            db.session.add(mx)

                    if status != 'Draft':
                        doc_la = Document(application_id=app.application_id, type='LA', file_url="#", upload_date=arr_date - timedelta(days=60), approval_status='Approved' if status not in ['WaitingProf', 'WaitingOffice'] else 'Pending')
                        db.session.add(doc_la)
                    
                    if status == 'MobilityModificationPending':
                        doc_mod = Document(application_id=app.application_id, type='LAModification', file_url="#", upload_date=arr_date + timedelta(days=20), approval_status='Pending')
                        db.session.add(doc_mod)

                    if status in ['Returned', 'WaitingProfRecognition', 'WaitingOfficeRecognition', 'Closed']:
                        doc_tr = Document(application_id=app.application_id, type='Transcript', file_url="#", upload_date=ret_date + timedelta(days=5), approval_status='Approved' if status == 'Closed' else 'Pending')
                        db.session.add(doc_tr)

            db.session.commit()
            print("\n" + "="*60)
            print("[SUCCESS] HEAVY SEED COMPLETED SUCCESSFULY.")
            print("Accedi con:")
            print(" - Studenti : studente1@unive.it ... studente35@unive.it")
            print(" - Docenti  : docente1@unive.it ... docente7@unive.it")
            print(" - Staff    : overseas1@unive.it ... overseas3@unive.it")
            print("Password per tutti: Password123!")
            print("="*60)

        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"\n[CRITICAL ERROR] Failed to seed database: {str(e)}\n")
            sys.exit(1)

if __name__ == '__main__':
    populate_database()