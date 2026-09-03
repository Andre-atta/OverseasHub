"""
Idempotent Database Seeding Script.
Adds or updates test data without affecting existing, unrelated records.
If a test record already exists, it is overwritten to maintain a consistent state.
"""
import sys
from datetime import date
from werkzeug.security import generate_password_hash
from sqlalchemy.exc import SQLAlchemyError

from app import create_app
from app.models import (
    db, User, Student, Lecturer, OverseasStaff,
    HostInstitution, MobilityApplication, Document, MappedExam
)

def upsert_user(email, **kwargs):
    """Inserts a new user or updates an existing one based on email."""
    user = User.query.filter_by(email=email).first()
    if user:
        for key, value in kwargs.items():
            setattr(user, key, value)
    else:
        user = User(email=email, **kwargs)
        db.session.add(user)
    db.session.flush()
    return user

def upsert_profile(model_class, user_id, **kwargs):
    """Inserts or updates a user role profile (Student, Lecturer, Staff)."""
    # Fixato il warning di SQLAlchemy 2.0 (da query.get a db.session.get)
    profile = db.session.get(model_class, user_id)
    if profile:
        for key, value in kwargs.items():
            setattr(profile, key, value)
    else:
        profile = model_class(user_id=user_id, **kwargs)
        db.session.add(profile)
    db.session.flush()
    return profile

def upsert_institution(name, **kwargs):
    """Inserts or updates an institution based on its name."""
    inst = HostInstitution.query.filter_by(institution_name=name).first()
    if inst:
        for key, value in kwargs.items():
            setattr(inst, key, value)
    else:
        inst = HostInstitution(institution_name=name, **kwargs)
        db.session.add(inst)
    db.session.flush()
    return inst

def populate_database():
    app = create_app()

    with app.app_context():
        print("[INFO] Starting idempotent database seeding process...")
        
        try:
            hashed_pwd = generate_password_hash("Password123!")

            # -----------------------------------------------------------------
            # 1. UPSERT USERS & ROLES
            # -----------------------------------------------------------------
            print("[INFO] Upserting institutional accounts (Lecturer, Staff)...")
            
            user_lecturer = upsert_user("docente@unive.it", password_hash=hashed_pwd, first_name="Andrea", last_name="Bianchi", birth_date=date(1978, 11, 22), street="Dorsoduro 3246", city="Venezia", zip_code=30123, province="VE", personal_phone="+390412345678")
            upsert_profile(Lecturer, user_lecturer.user_id, department="Informatica", office_number="Uff. 214")

            user_staff = upsert_user("overseas@unive.it", password_hash=hashed_pwd, first_name="Chiara", last_name="Verdi", birth_date=date(1985, 3, 30), street="Santa Croce", city="Venezia", zip_code=30135, province="VE")
            upsert_profile(OverseasStaff, user_staff.user_id, staff_code="STAFF_OVR_01")

            print("[INFO] Upserting student accounts...")
            
            s1 = upsert_user("studente1@unive.it", password_hash=hashed_pwd, first_name="Marco", last_name="Rossi", birth_date=date(2003, 5, 14), city="Venezia", zip_code=30100)
            upsert_profile(Student, s1.user_id, matriculation_number="891234", study_course="Informatica")

            s2 = upsert_user("studente2@unive.it", password_hash=hashed_pwd, first_name="Giulia", last_name="Neri", birth_date=date(2002, 8, 20), city="Mestre", zip_code=30170)
            upsert_profile(Student, s2.user_id, matriculation_number="892222", study_course="Ingegneria Fisica")

            s3 = upsert_user("studente3@unive.it", password_hash=hashed_pwd, first_name="Luca", last_name="Brambilla", birth_date=date(2001, 1, 10), city="Milano", zip_code=20100)
            upsert_profile(Student, s3.user_id, matriculation_number="893333", study_course="Intelligenza Artificiale")

            # -----------------------------------------------------------------
            # 2. UPSERT HOST INSTITUTIONS (16 UNIVERSITIES)
            # -----------------------------------------------------------------
            print("[INFO] Upserting host institutions with logos and coordinates...")
            
            inst_mit = upsert_institution("Massachusetts Institute of Technology (MIT)", country="United States", city="Cambridge", latitude=42.3601, longitude=-71.0942, website="https://web.mit.edu/", university_logo="/static/images/logo/1.png", is_active=True)
            inst_imperial = upsert_institution("Imperial College London", country="United Kingdom", city="London", latitude=51.4988, longitude=-0.1749, website="https://www.imperial.ac.uk/", university_logo="/static/images/logo/2.png", is_active=True)
            inst_stanford = upsert_institution("Stanford University", country="United States", city="Stanford", latitude=37.4275, longitude=-122.1697, website="https://www.stanford.edu/", university_logo="/static/images/logo/3.png", is_active=True)
            inst_eth = upsert_institution("ETH Zurich", country="Switzerland", city="Zürich", latitude=47.3763, longitude=8.5481, website="https://ethz.ch/de.html", university_logo="/static/images/logo/4.png", is_active=True)
            inst_hku = upsert_institution("The University of Hong Kong", country="Hong Kong SAR", city="Hong Kong", latitude=22.2830, longitude=114.1371, website="https://www.hku.hk/en", university_logo="/static/images/logo/5.png", is_active=True)
            inst_sydney = upsert_institution("The University of Sydney", country="Australia", city="Sydney", latitude=-33.8886, longitude=151.1873, website="https://www.sydney.edu.au/", university_logo="/static/images/logo/6.png", is_active=True)
            inst_mcgill = upsert_institution("McGill University", country="Canada", city="Montreal", latitude=45.5048, longitude=-73.5772, website="https://www.mcgill.ca/", university_logo="/static/images/logo/7.png", is_active=True)
            inst_ipparis = upsert_institution("Institut Polytechnique de Paris", country="France", city="Paris (Palaiseau)", latitude=48.7131, longitude=2.2100, website="https://www.ip-paris.fr/", university_logo="/static/images/logo/8.png", is_active=True)
            inst_ucla = upsert_institution("University of California, Los Angeles (UCLA)", country="United States", city="Los Angeles", latitude=34.0689, longitude=-118.4452, website="https://www.ucla.edu/", university_logo="/static/images/logo/9.png", is_active=True)
            inst_korea = upsert_institution("Korea University", country="South Korea", city="Seoul", latitude=37.5894, longitude=127.0324, website="https://www.korea.ac.kr/sites/ko/index.do", university_logo="/static/images/logo/10.png", is_active=True)
            inst_nyu = upsert_institution("New York University (NYU)", country="United States", city="New York City", latitude=40.7295, longitude=-73.9965, website="https://www.nyu.edu/", university_logo="/static/images/logo/11.png", is_active=True)
            inst_kfupm = upsert_institution("KFUPM", country="Saudi Arabia", city="Dhahran", latitude=26.3128, longitude=50.1444, website="https://www.kfupm.edu.sa/", university_logo="/static/images/logo/12.png", is_active=True)
            inst_kyoto = upsert_institution("Kyoto University", country="Japan", city="Kyoto", latitude=35.0262, longitude=135.7808, website="https://www.kyoto-u.ac.jp/en", university_logo="/static/images/logo/13.png", is_active=True)
            inst_uba = upsert_institution("Universidad de Buenos Aires (UBA)", country="Argentina", city="Ciudad Autónoma de Bs. A.", latitude=-34.5997, longitude=-58.3731, website="https://www.uba.ar/", university_logo="/static/images/logo/14.png", is_active=True)
            inst_bu = upsert_institution("Boston University", country="United States", city="Boston", latitude=42.3505, longitude=-71.1054, website="https://www.bu.edu/", university_logo="/static/images/logo/15.png", is_active=True)
            inst_iitb = upsert_institution("Indian Institute of Technology Bombay (IITB)", country="India", city="Mumbai", latitude=19.1334, longitude=72.9133, website="https://www.iitb.ac.in/", university_logo="/static/images/logo/16.png", is_active=True)

            # -----------------------------------------------------------------
            # 3. REBUILD TEST APPLICATIONS (USING CORRECT ENUM STATUSES)
            # -----------------------------------------------------------------
            print("[INFO] Rebuilding mobility applications for test users...")
            
            test_student_ids = [s1.user_id, s2.user_id, s3.user_id]
            apps_to_delete = MobilityApplication.query.filter(MobilityApplication.student_id.in_(test_student_ids)).all()
            for app_record in apps_to_delete:
                db.session.delete(app_record)
            db.session.flush()

            # Status corretti: "WaitingProf" (invece di WaitingLA), "InMobility" (invece di InProgress), "Draft" (invece di Created)
            app1 = MobilityApplication(student_id=s1.user_id, lecturer_id=user_lecturer.user_id, institution_id=inst_mit.institution_id, academic_year="2026/2027", expected_period="FirstSemester", application_status="WaitingProf")
            db.session.add(app1)
            db.session.flush()
            
            db.session.add_all([
                MappedExam(application_id=app1.application_id, foreign_code="CS-401", foreign_title="Cloud Systems", foreign_credits=6, local_code="CT0440", local_title="Sistemi Distribuiti", local_credits=6),
                MappedExam(application_id=app1.application_id, foreign_code="AI-302", foreign_title="Deep Learning", foreign_credits=8, local_code="CT0485", local_title="Machine Learning", local_credits=6)
            ])
            db.session.add(Document(application_id=app1.application_id, type="LA", file_url="/static/uploads/la_fake1.pdf", approval_status="Pending"))

            app2 = MobilityApplication(student_id=s2.user_id, lecturer_id=user_lecturer.user_id, institution_id=inst_eth.institution_id, academic_year="2026/2027", expected_period="FullYear", application_status="WaitingProf")
            db.session.add(app2)
            db.session.flush()
            
            db.session.add_all([
                MappedExam(application_id=app2.application_id, foreign_code="PHY-101", foreign_title="Quantum Mechanics", foreign_credits=12, local_code="PH1000", local_title="Fisica Quantistica", local_credits=12)
            ])
            db.session.add(Document(application_id=app2.application_id, type="LA", file_url="/static/uploads/la_fake2.pdf", approval_status="Pending"))

            app3 = MobilityApplication(student_id=s3.user_id, lecturer_id=user_lecturer.user_id, institution_id=inst_sydney.institution_id, academic_year="2025/2026", expected_period="SecondSemester", application_status="InMobility")
            db.session.add(app3)
            db.session.flush()
            
            db.session.add_all([
                MappedExam(application_id=app3.application_id, foreign_code="DS-500", foreign_title="Data Mining", foreign_credits=6, local_code="CT0500", local_title="Basi di Dati", local_credits=6)
            ])
            db.session.add(Document(application_id=app3.application_id, type="LA", file_url="/static/uploads/la_fake3.pdf", approval_status="Approved"))

            app4 = MobilityApplication(student_id=s1.user_id, lecturer_id=user_lecturer.user_id, institution_id=inst_kyoto.institution_id, academic_year="2027/2028", expected_period="FirstSemester", application_status="Draft")
            db.session.add(app4)

            # -----------------------------------------------------------------
            # COMMIT AND EXIT
            # -----------------------------------------------------------------
            db.session.commit()
            print("[SUCCESS] Database seeding completed successfully.")
            print("Credentials generated/updated:")
            print("  -> Lecturer:  docente@unive.it  | Password: Password123!")
            print("  -> Staff:     overseas@unive.it | Password: Password123!")
            print("  -> Student 1: studente1@unive.it (Waiting/Draft)")
            print("  -> Student 2: studente2@unive.it (Waiting)")
            print("  -> Student 3: studente3@unive.it (Approved)")
            sys.exit(0)

        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"\n[ERROR] Database transaction failed: {str(e)}\n")
            sys.exit(1)

if __name__ == '__main__':
    populate_database()