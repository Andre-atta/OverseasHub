-- OverseasHub PostgreSQL schema.
-- Execute this script in an empty development database.
-- It intentionally does not contain credentials or superuser commands.

CREATE TYPE expected_period_enum AS ENUM (
    'FirstSemester', 'SecondSemester', 'FullYear'
);

CREATE TYPE application_status_enum AS ENUM (
    'Draft', 'WaitingProf', 'WaitingOffice', 'PreDepartureOK',
    'InMobility', 'MobilityModificationPending', 'Returned',
    'WaitingProfRecognition', 'WaitingOfficeRecognition',
    'Closed', 'Cancelled'
);

CREATE TYPE doc_type_enum AS ENUM (
    'LA', 'LAModification', 'Transcript'
);

CREATE TYPE approval_status_enum AS ENUM (
    'Pending', 'Approved', 'Rejected'
);

CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    birth_date DATE NOT NULL,
    street VARCHAR(255),
    city VARCHAR(100),
    zip_code INTEGER,
    province VARCHAR(2),
    personal_phone VARCHAR(20)
);

CREATE TABLE students (
    user_id INTEGER PRIMARY KEY
        REFERENCES users(user_id) ON DELETE CASCADE,
    matriculation_number VARCHAR(20) UNIQUE NOT NULL,
    study_course VARCHAR(150) NOT NULL
);

CREATE TABLE lecturers (
    user_id INTEGER PRIMARY KEY
        REFERENCES users(user_id) ON DELETE CASCADE,
    department VARCHAR(150) NOT NULL,
    office_number VARCHAR(50)
);

CREATE TABLE overseas_staff (
    user_id INTEGER PRIMARY KEY
        REFERENCES users(user_id) ON DELETE CASCADE,
    staff_code VARCHAR(50) UNIQUE NOT NULL
);

CREATE TABLE host_institutions (
    institution_id SERIAL PRIMARY KEY,
    institution_name VARCHAR(255) UNIQUE NOT NULL,
    country VARCHAR(100) NOT NULL,
    city VARCHAR(100) NOT NULL,
    latitude NUMERIC(9, 6),
    longitude NUMERIC(9, 6),
    website VARCHAR(255),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    university_logo VARCHAR(500)
);

CREATE TABLE mobility_applications (
    application_id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL
        REFERENCES students(user_id) ON DELETE RESTRICT,
    lecturer_id INTEGER NOT NULL
        REFERENCES lecturers(user_id) ON DELETE RESTRICT,
    institution_id INTEGER NOT NULL
        REFERENCES host_institutions(institution_id) ON DELETE RESTRICT,
    academic_year VARCHAR(9) NOT NULL,
    expected_period expected_period_enum NOT NULL,
    application_status application_status_enum NOT NULL DEFAULT 'Draft',
    arrival_date DATE,
    return_date DATE,
    notes TEXT
);

CREATE TABLE documents (
    document_id SERIAL PRIMARY KEY,
    application_id INTEGER NOT NULL
        REFERENCES mobility_applications(application_id) ON DELETE CASCADE,
    type doc_type_enum NOT NULL,
    file_url VARCHAR(500) NOT NULL,
    upload_date DATE NOT NULL DEFAULT CURRENT_DATE,
    edit_date DATE,
    approval_status approval_status_enum NOT NULL DEFAULT 'Pending',
    rejection_reason TEXT
);

CREATE TABLE mapped_exams (
    mapping_id SERIAL PRIMARY KEY,
    application_id INTEGER NOT NULL
        REFERENCES mobility_applications(application_id) ON DELETE CASCADE,
    foreign_code VARCHAR(50) NOT NULL,
    foreign_title VARCHAR(255) NOT NULL,
    foreign_credits INTEGER NOT NULL,
    local_code VARCHAR(50) NOT NULL,
    local_title VARCHAR(255) NOT NULL,
    local_credits INTEGER NOT NULL,
    grade VARCHAR(10),
    honors BOOLEAN DEFAULT FALSE,
    exam_date DATE,
    status approval_status_enum NOT NULL DEFAULT 'Pending',
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);


