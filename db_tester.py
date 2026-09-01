"""
Script di popolamento iniziale (Seeding) del database.
Utilizza la factory function ufficiale dell'app e gestisce il rollback in caso di errore.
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

def populate_database():
    app = create_app()

    with app.app_context():
        print("⏳ Inizio procedura di popolamento database...")
        
        try:
            print("🧹 Pulizia tabelle esistenti...")
            MappedExam.query.delete()
            Document.query.delete()
            MobilityApplication.query.delete()
            HostInstitution.query.delete()
            Student.query.delete()
            Lecturer.query.delete()
            OverseasStaff.query.delete()
            User.query.delete()
            
            db.session.flush()

            print("🚀 Inserimento dati di test in corso...")

            # -----------------------------------------------------------------
            # 1. UTENTI BASE & DOCENTE/STAFF
            # -----------------------------------------------------------------
            hashed_pwd = generate_password_hash("Password123!")

            # Il Docente
            user_lecturer = User(email="docente@unive.it", password_hash=hashed_pwd, first_name="Andrea", last_name="Bianchi", birth_date=date(1978, 11, 22), street="Dorsoduro 3246", city="Venezia", zip_code=30123, province="VE", personal_phone="+390412345678")
            db.session.add(user_lecturer)
            db.session.flush()
            lecturer_profile = Lecturer(user_id=user_lecturer.user_id, department="Informatica", office_number="Uff. 214")
            db.session.add(lecturer_profile)

            # Lo Staff Overseas
            user_staff = User(email="overseas@unive.it", password_hash=hashed_pwd, first_name="Chiara", last_name="Verdi", birth_date=date(1985, 3, 30), street="Santa Croce", city="Venezia", zip_code=30135, province="VE")
            db.session.add(user_staff)
            db.session.flush()
            staff_profile = OverseasStaff(user_id=user_staff.user_id, staff_code="STAFF_OVR_01")
            db.session.add(staff_profile)

            # -----------------------------------------------------------------
            # 2. TRE STUDENTI DIVERSI
            # -----------------------------------------------------------------
            s1 = User(email="studente1@unive.it", password_hash=hashed_pwd, first_name="Marco", last_name="Rossi", birth_date=date(2003, 5, 14), city="Venezia", zip_code=30100)
            s2 = User(email="studente2@unive.it", password_hash=hashed_pwd, first_name="Giulia", last_name="Neri", birth_date=date(2002, 8, 20), city="Mestre", zip_code=30170)
            s3 = User(email="studente3@unive.it", password_hash=hashed_pwd, first_name="Luca", last_name="Brambilla", birth_date=date(2001, 1, 10), city="Milano", zip_code=20100)
            db.session.add_all([s1, s2, s3])
            db.session.flush()

            prof1 = Student(user_id=s1.user_id, matriculation_number="891234", study_course="Informatica")
            prof2 = Student(user_id=s2.user_id, matriculation_number="892222", study_course="Ingegneria Fisica")
            prof3 = Student(user_id=s3.user_id, matriculation_number="893333", study_course="Intelligenza Artificiale")
            db.session.add_all([prof1, prof2, prof3])

            # -----------------------------------------------------------------
            # 3. ISTITUZIONI OSPITANTI
            # -----------------------------------------------------------------
            inst_tokyo = HostInstitution(institution_name="Waseda University", country="Giappone", city="Tokyo", is_active=True)
            inst_melbourne = HostInstitution(institution_name="University of Melbourne", country="Australia", city="Melbourne", is_active=True)
            inst_boston = HostInstitution(institution_name="MIT", country="Stati Uniti", city="Boston", is_active=True)
            db.session.add_all([inst_tokyo, inst_melbourne, inst_boston])
            db.session.flush()

            # -----------------------------------------------------------------
            # 4. PRATICHE E DOCUMENTI (Scenari Vari per il Docente)
            # -----------------------------------------------------------------
            
            # Pratica 1: Studente 1, in attesa di valutazione (WaitingProf)
            app1 = MobilityApplication(student_id=s1.user_id, lecturer_id=user_lecturer.user_id, institution_id=inst_tokyo.institution_id, academic_year="2026/2027", expected_period="FirstSemester", application_status="WaitingProf")
            db.session.add(app1)
            db.session.flush()
            
            # Qui usiamo 'Pending' (è la nostra "Bozza / Esame Ombra")
            db.session.add_all([
                MappedExam(application_id=app1.application_id, foreign_code="CS-401", foreign_title="Cloud Systems", foreign_credits=6, local_code="CT0440", local_title="Sistemi Distribuiti", local_credits=6, status="Pending"),
                MappedExam(application_id=app1.application_id, foreign_code="AI-302", foreign_title="Deep Learning", foreign_credits=8, local_code="CT0485", local_title="Machine Learning", local_credits=6, status="Pending")
            ])
            db.session.add(Document(application_id=app1.application_id, type="LA", file_url="/static/uploads/la_fake1.pdf", approval_status="Pending"))

            # Pratica 2: Studente 2, in attesa di valutazione (WaitingProf)
            app2 = MobilityApplication(student_id=s2.user_id, lecturer_id=user_lecturer.user_id, institution_id=inst_boston.institution_id, academic_year="2026/2027", expected_period="FullYear", application_status="WaitingProf")
            db.session.add(app2)
            db.session.flush()
            
            # Qui usiamo 'Pending' (è la nostra "Bozza / Esame Ombra")
            db.session.add_all([
                MappedExam(application_id=app2.application_id, foreign_code="PHY-101", foreign_title="Quantum Mechanics", foreign_credits=12, local_code="PH1000", local_title="Fisica Quantistica", local_credits=12, status="Pending")
            ])
            db.session.add(Document(application_id=app2.application_id, type="LA", file_url="/static/uploads/la_fake2.pdf", approval_status="Pending"))

            # Pratica 3: Studente 3, GIÀ APPROVATA DAL PROF, in attesa Ufficio (WaitingOffice)
            app3 = MobilityApplication(student_id=s3.user_id, lecturer_id=user_lecturer.user_id, institution_id=inst_melbourne.institution_id, academic_year="2025/2026", expected_period="SecondSemester", application_status="WaitingOffice")
            db.session.add(app3)
            db.session.flush()
            
            # Qui usiamo 'Approved' (Questi sono esami Ufficiali, passati!)
            db.session.add_all([
                MappedExam(application_id=app3.application_id, foreign_code="DS-500", foreign_title="Data Mining", foreign_credits=6, local_code="CT0500", local_title="Basi di Dati", local_credits=6, status="Approved")
            ])
            db.session.add(Document(application_id=app3.application_id, type="LA", file_url="/static/uploads/la_fake3.pdf", approval_status="Approved"))

            # Pratica 4: Studente 1, in bozza (Draft) - Il docente NON deve vederla
            app4 = MobilityApplication(student_id=s1.user_id, lecturer_id=user_lecturer.user_id, institution_id=inst_melbourne.institution_id, academic_year="2027/2028", expected_period="FirstSemester", application_status="Draft")
            db.session.add(app4)

            # -----------------------------------------------------------------
            # COMMIT FINALE
            # -----------------------------------------------------------------
            db.session.commit()
            print("✅ Seeding completato con scenari multipli! Credenziali:")
            print("   -> Docente:  docente@unive.it  | Password: Password123!")
            print("   -> Studente 1 (In attesa/Bozza): studente1@unive.it")
            print("   -> Studente 2 (In attesa): studente2@unive.it")
            print("   -> Studente 3 (Approvato dal prof): studente3@unive.it")
            sys.exit(0)

        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"\n❌ ERRORE DATABASE: {str(e)}\n")
            sys.exit(1)
            
if __name__ == '__main__':
    populate_database()