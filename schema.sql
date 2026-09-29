-- OverseasHub PostgreSQL schema.
-- Execute this script in an empty development database.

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

-- =======================================================================
-- TRIGGER E FUNZIONI DI VALIDAZIONE (PL/pgSQL)
-- =======================================================================

-- 1. Un utente può appartenere a un solo ruolo
CREATE OR REPLACE FUNCTION check_ruolo_unico() RETURNS TRIGGER AS $$ 
BEGIN 
    IF TG_TABLE_NAME = 'students' THEN 
        IF EXISTS (SELECT 1 FROM lecturers WHERE user_id = NEW.user_id) OR 
           EXISTS (SELECT 1 FROM overseas_staff WHERE user_id = NEW.user_id) THEN 
            RAISE EXCEPTION 'Utente già associato a un altro ruolo'; 
        END IF; 
    ELSIF TG_TABLE_NAME = 'lecturers' THEN 
        IF EXISTS (SELECT 1 FROM students WHERE user_id = NEW.user_id) OR 
           EXISTS (SELECT 1 FROM overseas_staff WHERE user_id = NEW.user_id) THEN 
            RAISE EXCEPTION 'Utente già associato a un altro ruolo'; 
        END IF; 
    ELSIF TG_TABLE_NAME = 'overseas_staff' THEN 
        IF EXISTS (SELECT 1 FROM students WHERE user_id = NEW.user_id) OR 
           EXISTS (SELECT 1 FROM lecturers WHERE user_id = NEW.user_id) THEN 
            RAISE EXCEPTION 'Utente già associato a un altro ruolo'; 
        END IF; 
    END IF; 
    RETURN NEW; 
END; 
$$ LANGUAGE plpgsql; 

DROP TRIGGER IF EXISTS trg_ruolo_studente ON students;
CREATE TRIGGER trg_ruolo_studente BEFORE INSERT OR UPDATE ON students FOR EACH ROW EXECUTE FUNCTION check_ruolo_unico(); 

DROP TRIGGER IF EXISTS trg_ruolo_docente ON lecturers;
CREATE TRIGGER trg_ruolo_docente BEFORE INSERT OR UPDATE ON lecturers FOR EACH ROW EXECUTE FUNCTION check_ruolo_unico(); 

DROP TRIGGER IF EXISTS trg_ruolo_staff ON overseas_staff;
CREATE TRIGGER trg_ruolo_staff BEFORE INSERT OR UPDATE ON overseas_staff FOR EACH ROW EXECUTE FUNCTION check_ruolo_unico();


-- 2. Controllo delle transizioni della pratica 
CREATE OR REPLACE FUNCTION check_transizione_stato() RETURNS TRIGGER AS $$ 
BEGIN 
    IF TG_OP = 'INSERT' THEN
        IF NEW.application_status <> 'Draft' THEN
            RAISE EXCEPTION 'Stato iniziale non valido: una nuova pratica deve nascere in stato Draft';
        END IF;
        RETURN NEW;
    END IF;

    IF OLD.application_status = NEW.application_status THEN 
        RETURN NEW; 
    ELSIF OLD.application_status = 'Draft' AND NEW.application_status IN ('WaitingProf', 'Cancelled') THEN 
        RETURN NEW; 
    ELSIF OLD.application_status = 'WaitingProf' AND NEW.application_status IN ('WaitingOffice', 'Draft') THEN 
        RETURN NEW; 
    ELSIF OLD.application_status = 'WaitingOffice' AND NEW.application_status IN ('PreDepartureOK', 'Draft') THEN 
        RETURN NEW; 
    ELSIF OLD.application_status = 'PreDepartureOK' AND NEW.application_status = 'InMobility' THEN 
        RETURN NEW; 
    ELSIF OLD.application_status = 'InMobility' AND NEW.application_status IN ('MobilityModificationPending', 'Returned') THEN 
        RETURN NEW; 
    ELSIF OLD.application_status = 'MobilityModificationPending' AND NEW.application_status = 'InMobility' THEN 
        RETURN NEW; 
    ELSIF OLD.application_status = 'Returned' AND NEW.application_status = 'WaitingProfRecognition' THEN 
        RETURN NEW; 
    ELSIF OLD.application_status = 'WaitingProfRecognition' AND NEW.application_status IN ('WaitingOfficeRecognition', 'Returned') THEN 
        RETURN NEW; 
    ELSIF OLD.application_status = 'WaitingOfficeRecognition' AND NEW.application_status IN ('Closed', 'Returned') THEN 
        RETURN NEW; 
    ELSE 
        RAISE EXCEPTION 'Transizione di stato non consentita: % -> %', OLD.application_status, NEW.application_status; 
    END IF; 
END; 
$$ LANGUAGE plpgsql; 

DROP TRIGGER IF EXISTS trg_transizione_stato ON mobility_applications;
CREATE TRIGGER trg_transizione_stato BEFORE INSERT OR UPDATE ON mobility_applications FOR EACH ROW EXECUTE FUNCTION check_transizione_stato();


-- =======================================================================
-- VINCOLI DI INTEGRITÀ (CHECK CONSTRAINTS)
-- =======================================================================

-- Impedisce l'inserimento di crediti nulli o negativi negli esami mappati
ALTER TABLE mapped_exams
    ADD CONSTRAINT ck_foreign_credits_positive CHECK (foreign_credits > 0),
    ADD CONSTRAINT ck_local_credits_positive CHECK (local_credits > 0);

-- Forza la motivazione testuale obbligatoria in caso di rifiuto di un documento
ALTER TABLE documents
    ADD CONSTRAINT ck_rejection_reason_required CHECK (
        approval_status <> 'Rejected' OR rejection_reason IS NOT NULL
    );
