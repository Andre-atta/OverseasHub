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
    profile = model_class.query.get(user_id)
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

        # -----------------------------------------------------------------
        # 0. CREAZIONE DELLE TABELLE (NUOVO)
        # -----------------------------------------------------------------
        try:
            print("[INFO] Creazione delle tabelle nel database (se non esistono)...")
            db.create_all()
            print("[SUCCESS] Tabelle verificate/create con successo.")
        except Exception as e:
            print(f"[ERROR] Impossibile creare le tabelle: {str(e)}")
            sys.exit(1)

        try:
            hashed_pwd = generate_password_hash("Password123!")

            # -----------------------------------------------------------------
            # 1. UPSERT USERS & ROLES
            # -----------------------------------------------------------------
            print("[INFO] Upserting institutional accounts (Lecturer, Staff)...")

            user_lecturer = upsert_user("docente@unive.it", password_hash=hashed_pwd, first_name="Andrea",
                                        last_name="Bianchi", birth_date=date(1978, 11, 22), street="Dorsoduro 3246",
                                        city="Venezia", zip_code=30123, province="VE", personal_phone="+390412345678")
            upsert_profile(Lecturer, user_lecturer.user_id, department="Informatica", office_number="Uff. 214")

            user_staff = upsert_user("overseas@unive.it", password_hash=hashed_pwd, first_name="Chiara",
                                     last_name="Verdi", birth_date=date(1985, 3, 30), street="Santa Croce",
                                     city="Venezia", zip_code=30135, province="VE")
            upsert_profile(OverseasStaff, user_staff.user_id, staff_code="STAFF_OVR_01")

            print("[INFO] Upserting student accounts...")

            s1 = upsert_user("studente1@unive.it", password_hash=hashed_pwd, first_name="Marco", last_name="Rossi",
                             birth_date=date(2003, 5, 14), city="Venezia", zip_code=30100)
            upsert_profile(Student, s1.user_id, matriculation_number="891234", study_course="Informatica")

            s2 = upsert_user("studente2@unive.it", password_hash=hashed_pwd, first_name="Giulia", last_name="Neri",
                             birth_date=date(2002, 8, 20), city="Mestre", zip_code=30170)
            upsert_profile(Student, s2.user_id, matriculation_number="892222", study_course="Ingegneria Fisica")

            s3 = upsert_user("studente3@unive.it", password_hash=hashed_pwd, first_name="Luca", last_name="Brambilla",
                             birth_date=date(2001, 1, 10), city="Milano", zip_code=20100)
            upsert_profile(Student, s3.user_id, matriculation_number="893333", study_course="Intelligenza Artificiale")

            # -----------------------------------------------------------------
            # 2. UPSERT HOST INSTITUTIONS
            # -----------------------------------------------------------------
            print("[INFO] Upserting host institutions...")
            inst_tokyo = upsert_institution("Waseda University", country="Giappone", city="Tokyo", is_active=True)
            inst_melbourne = upsert_institution("University of Melbourne", country="Australia", city="Melbourne",
                                                is_active=True)
            inst_boston = upsert_institution("MIT", country="Stati Uniti", city="Boston", is_active=True)

            # -----------------------------------------------------------------
            # 3. REBUILD TEST APPLICATIONS
            # -----------------------------------------------------------------
            print("[INFO] Rebuilding mobility applications for test users...")

            # Remove existing applications for these specific test users to prevent duplication
            test_student_ids = [s1.user_id, s2.user_id, s3.user_id]
            apps_to_delete = MobilityApplication.query.filter(
                MobilityApplication.student_id.in_(test_student_ids)).all()
            for app_record in apps_to_delete:
                db.session.delete(app_record)
            db.session.flush()

            # Insert fresh applications
            app1 = MobilityApplication(student_id=s1.user_id, lecturer_id=user_lecturer.user_id,
                                       institution_id=inst_tokyo.institution_id, academic_year="2026/2027",
                                       expected_period="FirstSemester", application_status="WaitingProf")
            db.session.add(app1)
            db.session.flush()

            db.session.add_all([
                MappedExam(application_id=app1.application_id, foreign_code="CS-401", foreign_title="Cloud Systems",
                           foreign_credits=6, local_code="CT0440", local_title="Sistemi Distribuiti", local_credits=6),
                MappedExam(application_id=app1.application_id, foreign_code="AI-302", foreign_title="Deep Learning",
                           foreign_credits=8, local_code="CT0485", local_title="Machine Learning", local_credits=6)
            ])
            db.session.add(
                Document(application_id=app1.application_id, type="LA", file_url="/static/uploads/la_fake1.pdf",
                         approval_status="Pending"))

            app2 = MobilityApplication(student_id=s2.user_id, lecturer_id=user_lecturer.user_id,
                                       institution_id=inst_boston.institution_id, academic_year="2026/2027",
                                       expected_period="FullYear", application_status="WaitingProf")
            db.session.add(app2)
            db.session.flush()

            db.session.add_all([
                MappedExam(application_id=app2.application_id, foreign_code="PHY-101",
                           foreign_title="Quantum Mechanics", foreign_credits=12, local_code="PH1000",
                           local_title="Fisica Quantistica", local_credits=12)
            ])
            db.session.add(
                Document(application_id=app2.application_id, type="LA", file_url="/static/uploads/la_fake2.pdf",
                         approval_status="Pending"))

            app3 = MobilityApplication(student_id=s3.user_id, lecturer_id=user_lecturer.user_id,
                                       institution_id=inst_melbourne.institution_id, academic_year="2025/2026",
                                       expected_period="SecondSemester", application_status="InMobility")
            db.session.add(app3)
            db.session.flush()

            db.session.add_all([
                MappedExam(application_id=app3.application_id, foreign_code="DS-500", foreign_title="Data Mining",
                           foreign_credits=6, local_code="CT0500", local_title="Basi di Dati", local_credits=6)
            ])
            db.session.add(
                Document(application_id=app3.application_id, type="LA", file_url="/static/uploads/la_fake3.pdf",
                         approval_status="Approved"))

            app4 = MobilityApplication(student_id=s1.user_id, lecturer_id=user_lecturer.user_id,
                                       institution_id=inst_melbourne.institution_id, academic_year="2027/2028",
                                       expected_period="FirstSemester", application_status="Draft")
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