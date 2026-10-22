"""
=======================================================================
OverseasHub - Database Models Definitions
=======================================================================

-----------------------------------------
This module defines the SQLAlchemy ORM models representing the core entities
of the OverseasHub application. It uses a Multi-Table Inheritance approach
to handle specific user roles (Student, Lecturer, OverseasStaff) 
inheriting from a base User class.

The module also defines the domain entities for handling mobility applications,
host institutions, required documents, and mapped exams.

=======================================================================
"""

from datetime import date
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from sqlalchemy import Enum

db = SQLAlchemy()

# ==============================================================================
# 1. ENUMERATED TYPES (PostgreSQL ENUM mapping)
# ==============================================================================

EXPECTED_PERIOD_ENUM = Enum(
    'FirstSemester', 'SecondSemester', 'FullYear', 
    name='expected_period_enum', 
    create_type=False
)

APPLICATION_STATUS_ENUM = Enum(
    'Draft', 'WaitingProf', 'WaitingOffice', 'PreDepartureOK', 
    'InMobility', 'MobilityModificationPending', 'Returned', 
    'WaitingProfRecognition', 'WaitingOfficeRecognition', 'Closed', 'Cancelled',
    name='application_status_enum', 
    create_type=False
)

DOC_TYPE_ENUM = Enum(
    'LA', 'LAModification', 'Transcript', 
    name='doc_type_enum', 
    create_type=False
)

APPROVAL_STATUS_ENUM = Enum(
    'Pending', 'Approved', 'Rejected', 
    name='approval_status_enum', 
    create_type=False
)

# ==============================================================================
# BASE USER & ROLE MODELS
# ==============================================================================

class User(db.Model, UserMixin):
    __tablename__ = 'users'

    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    birth_date = db.Column(db.Date, nullable=False)
    
    street = db.Column(db.String(255))
    city = db.Column(db.String(100))
    zip_code = db.Column(db.Integer)
    province = db.Column(db.String(2))
    personal_phone = db.Column(db.String(20))

    student = db.relationship('Student', backref='user', uselist=False, cascade='all, delete-orphan')
    lecturer = db.relationship('Lecturer', backref='user', uselist=False, cascade='all, delete-orphan')
    overseas_staff = db.relationship('OverseasStaff', backref='user', uselist=False, cascade='all, delete-orphan')

    def get_id(self):
        return str(self.user_id)

    @property
    def role(self):
        if self.student: return 'student'
        if self.lecturer: return 'lecturer'
        if self.overseas_staff: return 'overseas_staff'
        return 'unknown'

class Student(db.Model):
    __tablename__ = 'students'
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'), primary_key=True)
    matriculation_number = db.Column(db.String(20), unique=True, nullable=False)
    study_course = db.Column(db.String(150), nullable=False)
    
    applications = db.relationship('MobilityApplication', backref='student', lazy=True)

class Lecturer(db.Model):
    __tablename__ = 'lecturers'
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'), primary_key=True)
    department = db.Column(db.String(150), nullable=False)
    office_number = db.Column(db.String(50))
    
    applications = db.relationship('MobilityApplication', backref='lecturer', lazy=True)

class OverseasStaff(db.Model):
    __tablename__ = 'overseas_staff'
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'), primary_key=True)
    staff_code = db.Column(db.String(50), unique=True, nullable=False)


# ==============================================================================
# DOMAIN MODELS (INSTITUTIONS & MOBILITY PROCESS)
# ==============================================================================

class HostInstitution(db.Model):
    __tablename__ = 'host_institutions'
    
    institution_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    institution_name = db.Column(db.String(255), unique=True, nullable=False)
    country = db.Column(db.String(100), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    latitude = db.Column(db.Numeric(9, 6))
    longitude = db.Column(db.Numeric(9, 6))
    website = db.Column(db.String(255))
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    university_logo = db.Column(db.String(500))
    
    applications = db.relationship('MobilityApplication', backref='institution', lazy=True)

class MobilityApplication(db.Model):
    __tablename__ = 'mobility_applications'

    application_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.user_id', ondelete='RESTRICT'), nullable=False)
    lecturer_id = db.Column(db.Integer, db.ForeignKey('lecturers.user_id', ondelete='RESTRICT'), nullable=False)
    institution_id = db.Column(db.Integer, db.ForeignKey('host_institutions.institution_id', ondelete='RESTRICT'), nullable=False)
    
    academic_year = db.Column(db.String(9), nullable=False)
    expected_period = db.Column(EXPECTED_PERIOD_ENUM, nullable=False)
    
    application_status = db.Column(APPLICATION_STATUS_ENUM, nullable=False, default='Draft')
    
    arrival_date = db.Column(db.Date)
    return_date = db.Column(db.Date)
    notes = db.Column(db.Text)

    documents = db.relationship('Document', backref='application', cascade='all, delete-orphan', lazy=True)
    mapped_exams = db.relationship('MappedExam', backref='application', cascade='all, delete-orphan', lazy=True)

class Document(db.Model):
    __tablename__ = 'documents'

    document_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    application_id = db.Column(db.Integer, db.ForeignKey('mobility_applications.application_id', ondelete='CASCADE'), nullable=False)
    
    type = db.Column(DOC_TYPE_ENUM, nullable=False)
    file_url = db.Column(db.String(500), nullable=False)
    upload_date = db.Column(db.Date, nullable=False, default=date.today)
    edit_date = db.Column(db.Date)
    
    approval_status = db.Column(APPROVAL_STATUS_ENUM, nullable=False, default='Pending')
    rejection_reason = db.Column(db.Text)

class MappedExam(db.Model):
    __tablename__ = 'mapped_exams'

    mapping_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    application_id = db.Column(db.Integer, db.ForeignKey('mobility_applications.application_id', ondelete='CASCADE'), nullable=False)
    
    foreign_code = db.Column(db.String(50), nullable=False)
    foreign_title = db.Column(db.String(255), nullable=False)
    foreign_credits = db.Column(db.Integer, nullable=False)
    
    local_code = db.Column(db.String(50), nullable=False)
    local_title = db.Column(db.String(255), nullable=False)
    local_credits = db.Column(db.Integer, nullable=False)
    
    grade = db.Column(db.String(10))
    honors = db.Column(db.Boolean, default=False)
    exam_date = db.Column(db.Date)
    
    status = db.Column(APPROVAL_STATUS_ENUM, nullable=False, default='Pending')
    is_active = db.Column(db.Boolean, nullable=False, default=True)