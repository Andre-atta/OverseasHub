"""
=======================================================================
OverseasHub - Idempotent Database Seeding Script
=======================================================================

Adds or updates base test data (Users, Roles, Institutions) without 
affecting existing or unrelated records. If a core record already exists, 
it is safely overwritten to maintain a consistent state.

Architectural Features:

- Safe Upserts: Utilizes targeted queries to prevent UniqueConstraint 
  violations upon multiple consecutive executions.

- Idempotency: Running this script 1 time or 100 times results in the 
  exact same database state.

- Pure Provisioning: Strictly provisions core entities; does NOT generate 
  transactional data (Applications) to keep the testing environment clean.

=======================================================================
"""
import sys
from datetime import date
from werkzeug.security import generate_password_hash
from sqlalchemy.exc import SQLAlchemyError

from app import create_app
from app.models import (
    db, User, Student, Lecturer, OverseasStaff, HostInstitution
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
    """
    Inserts or updates a specialized user role profile.
    Uses filter_by(user_id) instead of db.session.get() to safely locate 
    profiles even when user_id is a Foreign Key rather than a Primary Key.
    """
    profile = model_class.query.filter_by(user_id=user_id).first()
    if profile:
        for key, value in kwargs.items():
            setattr(profile, key, value)
    else:
        profile = model_class(user_id=user_id, **kwargs)
        db.session.add(profile)
    db.session.flush()
    return profile

def upsert_institution(name, **kwargs):
    """Inserts or updates an institution based on its unique name."""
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
    """Executes the seeding workflow for core entities."""
    app = create_app()

    with app.app_context():
        print("[INFO] Starting idempotent database seeding process...")
        
        try:
            hashed_pwd = generate_password_hash("Password123!")

            # -----------------------------------------------------------------
            # 1. UPSERT LECTURERS 
            # -----------------------------------------------------------------
            print("[INFO] Provisioning Lecturer accounts...")
            l1 = upsert_user("docente1@unive.it", password_hash=hashed_pwd, first_name="Andrea", last_name="Bianchi", birth_date=date(1978, 11, 22), street="Dorsoduro 3246", city="Venezia", zip_code=30123, province="VE", personal_phone="+3904111111")
            upsert_profile(Lecturer, l1.user_id, department="Dipartimento di Scienze Ambientali, Informatica e Statistica (DAIS)", office_number="Uff. 214")

            l2 = upsert_user("docente2@unive.it", password_hash=hashed_pwd, first_name="Laura", last_name="Neri", birth_date=date(1980, 5, 14), street="Via Roma 1", city="Mestre", zip_code=30170, province="VE", personal_phone="+3904222222")
            upsert_profile(Lecturer, l2.user_id, department="Dipartimento di Management", office_number="Uff. 101")

            l3 = upsert_user("docente3@unive.it", password_hash=hashed_pwd, first_name="Marco", last_name="Gialli", birth_date=date(1975, 2, 28), street="San Polo 12", city="Venezia", zip_code=30125, province="VE", personal_phone="+3904333333")
            upsert_profile(Lecturer, l3.user_id, department="Dipartimento di Economia (DEC)", office_number="Uff. 305")

            # -----------------------------------------------------------------
            # 2. UPSERT OVERSEAS STAFF 
            # -----------------------------------------------------------------
            print("[INFO] Provisioning Staff accounts...")
            st1 = upsert_user("overseas1@unive.it", password_hash=hashed_pwd, first_name="Chiara", last_name="Verdi", birth_date=date(1985, 3, 30), street="Santa Croce", city="Venezia", zip_code=30135, province="VE")
            upsert_profile(OverseasStaff, st1.user_id, staff_code="STAFF_OVR_01")

            st2 = upsert_user("overseas2@unive.it", password_hash=hashed_pwd, first_name="Paolo", last_name="Bruni", birth_date=date(1990, 7, 12), street="Cannaregio", city="Venezia", zip_code=30121, province="VE")
            upsert_profile(OverseasStaff, st2.user_id, staff_code="STAFF_OVR_02")

            st3 = upsert_user("overseas3@unive.it", password_hash=hashed_pwd, first_name="Silvia", last_name="Moro", birth_date=date(1988, 1, 5), street="Giudecca", city="Venezia", zip_code=30133, province="VE")
            upsert_profile(OverseasStaff, st3.user_id, staff_code="STAFF_OVR_03")

            # -----------------------------------------------------------------
            # 3. UPSERT STUDENTS (x3) 
            # -----------------------------------------------------------------
            print("[INFO] Provisioning Student accounts...")
            s1 = upsert_user("studente1@unive.it", password_hash=hashed_pwd, first_name="Marco", last_name="Rossi", birth_date=date(2003, 5, 14), city="Venezia", zip_code=30100)
            upsert_profile(Student, s1.user_id, matriculation_number="891234", study_course="Informatica")

            s2 = upsert_user("studente2@unive.it", password_hash=hashed_pwd, first_name="Giulia", last_name="Neri", birth_date=date(2002, 8, 20), city="Mestre", zip_code=30170)
            upsert_profile(Student, s2.user_id, matriculation_number="892222", study_course="Data Science")

            s3 = upsert_user("studente3@unive.it", password_hash=hashed_pwd, first_name="Luca", last_name="Brambilla", birth_date=date(2001, 1, 10), city="Milano", zip_code=20100)
            upsert_profile(Student, s3.user_id, matriculation_number="893333", study_course="Economia Aziendale")

            # -----------------------------------------------------------------
            # 4. UPSERT HOST INSTITUTIONS (16 UNIVERSITIES)
            # -----------------------------------------------------------------
            print("[INFO] Provisioning Host Institutions with geodata...")
            upsert_institution("Massachusetts Institute of Technology (MIT)", country="United States", city="Cambridge", latitude=42.3601, longitude=-71.0942, website="https://web.mit.edu/", university_logo="/static/images/logo/1.png", is_active=True)
            upsert_institution("Imperial College London", country="United Kingdom", city="London", latitude=51.4988, longitude=-0.1749, website="https://www.imperial.ac.uk/", university_logo="/static/images/logo/2.png", is_active=True)
            upsert_institution("Stanford University", country="United States", city="Stanford", latitude=37.4275, longitude=-122.1697, website="https://www.stanford.edu/", university_logo="/static/images/logo/3.png", is_active=True)
            upsert_institution("ETH Zurich", country="Switzerland", city="Zürich", latitude=47.3763, longitude=8.5481, website="https://ethz.ch/de.html", university_logo="/static/images/logo/4.png", is_active=True)
            upsert_institution("The University of Hong Kong", country="Hong Kong SAR", city="Hong Kong", latitude=22.2830, longitude=114.1371, website="https://www.hku.hk/en", university_logo="/static/images/logo/5.png", is_active=True)
            upsert_institution("The University of Sydney", country="Australia", city="Sydney", latitude=-33.8886, longitude=151.1873, website="https://www.sydney.edu.au/", university_logo="/static/images/logo/6.png", is_active=True)
            upsert_institution("McGill University", country="Canada", city="Montreal", latitude=45.5048, longitude=-73.5772, website="https://www.mcgill.ca/", university_logo="/static/images/logo/7.png", is_active=True)
            upsert_institution("Institut Polytechnique de Paris", country="France", city="Paris (Palaiseau)", latitude=48.7131, longitude=2.2100, website="https://www.ip-paris.fr/", university_logo="/static/images/logo/8.png", is_active=True)
            upsert_institution("University of California, Los Angeles (UCLA)", country="United States", city="Los Angeles", latitude=34.0689, longitude=-118.4452, website="https://www.ucla.edu/", university_logo="/static/images/logo/9.png", is_active=True)
            upsert_institution("Korea University", country="South Korea", city="Seoul", latitude=37.5894, longitude=127.0324, website="https://www.korea.ac.kr/sites/ko/index.do", university_logo="/static/images/logo/10.png", is_active=True)
            upsert_institution("New York University (NYU)", country="United States", city="New York City", latitude=40.7295, longitude=-73.9965, website="https://www.nyu.edu/", university_logo="/static/images/logo/11.png", is_active=True)
            upsert_institution("KFUPM", country="Saudi Arabia", city="Dhahran", latitude=26.3128, longitude=50.1444, website="https://www.kfupm.edu.sa/", university_logo="/static/images/logo/12.png", is_active=True)
            upsert_institution("Kyoto University", country="Japan", city="Kyoto", latitude=35.0262, longitude=135.7808, website="https://www.kyoto-u.ac.jp/en", university_logo="/static/images/logo/13.png", is_active=True)
            upsert_institution("Universidad de Buenos Aires (UBA)", country="Argentina", city="Ciudad Autónoma de Bs. A.", latitude=-34.5997, longitude=-58.3731, website="https://www.uba.ar/", university_logo="/static/images/logo/14.png", is_active=True)
            upsert_institution("Boston University", country="United States", city="Boston", latitude=42.3505, longitude=-71.1054, website="https://www.bu.edu/", university_logo="/static/images/logo/15.png", is_active=True)
            upsert_institution("Indian Institute of Technology Bombay (IITB)", country="India", city="Mumbai", latitude=19.1334, longitude=72.9133, website="https://www.iitb.ac.in/", university_logo="/static/images/logo/16.png", is_active=True)

            # -----------------------------------------------------------------
            # COMMIT AND EXIT
            # -----------------------------------------------------------------
            db.session.commit()
            print("\n[SUCCESS] Baseline seeding completed successfully.")
            print("Transactional records (Applications) have been intentionally omitted.")
            print("=" * 60)
            print("Generated Core Credentials (Password for all: Password123!):")
            print("  Students : studente1@unive.it, studente2@unive.it, studente3@unive.it")
            print("  Lecturers: docente1@unive.it, docente2@unive.it, docente3@unive.it")
            print("  Staff    : overseas1@unive.it, overseas2@unive.it, overseas3@unive.it")
            print("=" * 60)
            sys.exit(0)

        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"\n[ERROR] Database transaction failed: {str(e)}\n")
            sys.exit(1)

if __name__ == '__main__':
    populate_database()