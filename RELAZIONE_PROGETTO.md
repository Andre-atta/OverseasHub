# OverseasHub

## Relazione tecnica di progetto

**Corso:** Basi di Dati – Modulo 2  
**Anno accademico:** 2025/2026  
**DBMS:** PostgreSQL  
**Applicazione:** piattaforma web per la gestione delle mobilità Overseas


## Indice

1. [Introduzione](#1-introduzione)
2. [Funzionalità principali](#2-funzionalità-principali)
3. [Progettazione concettuale e logica](#3-progettazione-concettuale-e-logica-della-base-di-dati)
4. [Query principali](#4-query-principali)
5. [Scelte progettuali](#5-principali-scelte-progettuali)
6. [Ulteriori informazioni](#6-ulteriori-informazioni)
7. [Conclusioni](#7-conclusioni)
8. [Appendice A – Contributo al progetto](#appendice-a--contributo-al-progetto)
9. [Appendice B – Avvio e verifica](#appendice-b--avvio-e-verifica)

---

## 1. Introduzione

### 1.1 Obiettivo dell’applicazione

OverseasHub è una web application per la gestione delle pratiche di mobilità internazionale degli studenti di Ca’ Foscari verso istituzioni partner extra-europee. L’applicazione digitalizza il percorso amministrativo e accademico che precede la partenza, accompagna lo studente durante il soggiorno e gestisce il rientro con il riconoscimento degli esami.

La piattaforma nasce dallo scenario del programma Overseas descritto nella traccia del progetto. Il problema applicativo consiste nel coordinare dati anagrafici, istituzioni ospitanti, piani di studio, documenti e approvazioni di soggetti diversi. Ogni informazione viene memorizzata una sola volta nel database e resa disponibile alle funzionalità che ne hanno bisogno, secondo il ruolo dell’utente.

Gli attori principali sono:

| Attore | Responsabilità |
| --- | --- |
| Studente | Crea una o più pratiche, sceglie sede e docente, inserisce il mapping degli esami, carica Learning Agreement e Transcript of Records, registra date e voti. |
| Docente referente | Valuta il Learning Agreement, le modifiche in itinere e la documentazione relativa al riconoscimento degli esami. |
| Ufficio Overseas | Gestisce le istituzioni, verifica la completezza amministrativa, consulta tutte le pratiche e chiude il procedimento. |
| Amministratore tecnico | Dispone di una console di supporto per ispezionare e ripulire i dati durante sviluppo e testing. |

Il sistema è un monolite web modulare. Flask riceve la richiesta, interroga PostgreSQL tramite SQLAlchemy, costruisce il contesto Jinja e restituisce una pagina HTML. CSS e JavaScript migliorano l’esperienza nel browser, ma la validità dei dati e l’autorizzazione sono responsabilità del backend.

### 1.2 Struttura del documento

La relazione segue i punti richiesti dalla traccia:

1. l’introduzione chiarisce lo scopo e il perimetro;
2. la seconda sezione presenta le funzionalità e il workflow;
3. la terza illustra il modello ad oggetti, la trasformazione relazionale e il DDL;
4. la quarta riporta query SQL rappresentative delle operazioni implementate tramite ORM;
5. la quinta motiva integrità, autorizzazioni, stati, allegati e aspetti fisici;
6. la sesta descrive tecnologie, struttura del codice, avvio e limiti;
7. l’appendice assegna il contributo ai membri del gruppo.

La documentazione è accompagnata dalle due documentazioni tecniche specifiche:

- [`backend.md`](backend.md), dedicato a configurazione, modelli, blueprint e script Python;
- [`frontend.md`](frontend.md), dedicato ai template HTML, ai fogli CSS e al JavaScript.

### 1.3 Architettura generale

```mermaid
flowchart TD
    U[Utente nel browser] -->|HTTP GET/POST| F[Flask application]
    F --> A[Blueprint autenticazione]
    F --> S[Blueprint studente]
    F --> L[Blueprint docente]
    F --> O[Blueprint ufficio Overseas]
    F --> AD[Console amministrativa]
    A --> ORM[SQLAlchemy ORM]
    S --> ORM
    L --> ORM
    O --> ORM
    AD --> ORM
    ORM --> PG[(PostgreSQL)]
    S --> FS[Filesystem upload]
    O --> FS
    F --> J[Jinja templates]
    J --> U
    U --> CSS[CSS e JavaScript]
    CSS --> U
```

Il database conserva i dati strutturati e i metadati dei documenti. I file PDF e i loghi sono salvati nel filesystem applicativo; nella tabella `documents` o `host_institutions` viene registrato il percorso da utilizzare per il recupero. Questa scelta evita di inserire file binari direttamente nelle colonne relazionali, mantenendo il database più semplice da interrogare.

---

## 2. Funzionalità principali

### 2.1 Registrazione, login e ruoli

La registrazione crea un record comune in `users` e un record specializzato in una delle tre tabelle di profilo. Per uno studente vengono richiesti matricola e corso di studio; per un docente il dipartimento; per il personale Overseas un codice interno.

Le password vengono memorizzate come hash tramite Werkzeug. Gli studenti accedono direttamente alla dashboard, mentre docenti e staff seguono un passaggio OTP simulato, con codice generato dal backend in modalità di sviluppo. Il recupero password usa un token firmato con `itsdangerous` e una scadenza di quindici minuti.

Il ruolo non è memorizzato in una colonna `role`: `User.role` lo determina verificando quale profilo collegato esiste. Il backend usa il ruolo per filtrare le rotte e decidere il dashboard di destinazione.

### 2.2 Gestione delle istituzioni partner

L’ufficio può creare, aggiornare, disattivare e consultare le istituzioni ospitanti. Ogni istituzione contiene almeno nome, paese e città, come richiesto dalla traccia; il progetto aggiunge coordinate geografiche, sito web, logo e flag `is_active`.

Una sede disattivata non viene proposta nelle nuove pratiche, ma resta disponibile nello storico. La cancellazione fisica è consentita solo se non esistono pratiche collegate; in caso contrario viene usato il soft disable.

La pagina pubblica mostra le istituzioni attive e quelle con coordinate valide anche sul globo interattivo. La pagina dello studente offre una ricerca locale per nome, città e paese.

### 2.3 Creazione di una pratica

Uno studente autenticato può creare più pratiche, purché non violi i controlli di periodo e sovrapposizione. La pratica contiene:

- anno accademico;
- istituzione ospitante;
- periodo previsto (`FirstSemester`, `SecondSemester`, `FullYear`);
- docente referente;
- eventuali note;
- date effettive, compilate nella fase successiva;
- uno o più mapping degli esami.

Il mapping registra codice, titolo e crediti dell’insegnamento estero e del corrispondente insegnamento locale. Gli esami vengono creati nello stato `Pending` e diventano ufficiali dopo la valutazione accademica.

Prima del salvataggio il client controlla la compilazione dei campi, la coerenza delle date e le sovrapposizioni visualizzate nel calendario. Il backend ripete i controlli, perché la validazione JavaScript può essere aggirata o non essere eseguita.

### 2.4 Learning Agreement

Il Learning Agreement viene trattato come allegato. Lo studente seleziona un PDF e lo invia alla rotta `/dashboard/studente/upload-la`. Il backend usa `secure_filename`, salva il file nella directory `static/uploads/la` e registra un `Document` con tipo `LA` e stato `Pending`.

Il caricamento di un primo Learning Agreement porta la pratica da `Draft` a `WaitingProf`. Il docente vede le pratiche assegnate, apre il documento e può approvare o rifiutare. In caso di rifiuto deve fornire una motivazione; il documento conserva stato, motivazione e data di modifica.

Quando il docente approva, la pratica passa a `WaitingOffice`. L’ufficio può verificare il procedimento e portarlo a `PreDepartureOK`.

### 2.5 Verifica pre-partenza e mobilità

La pratica non può essere attivata direttamente dallo studente: deve prima raggiungere `PreDepartureOK` e avere date di arrivo e rientro valide. La rotta di conferma controlla che il rientro sia successivo all’arrivo, che la durata non superi il limite applicativo e che non ci siano sovrapposizioni con altre mobilità dello stesso studente.

L’azione di attivazione porta la pratica a `InMobility`. In questa fase lo studente può visualizzare documenti, esami e date e può proporre una modifica al piano.

### 2.6 Modifiche in itinere

La modifica del Learning Agreement viene aperta solo per una pratica in `InMobility`. La pratica passa a `MobilityModificationPending`; gli esami modificati sono gestiti come record `Pending`, lasciando disponibili quelli precedentemente approvati.

Il docente può approvare la modifica. In quel caso gli esami approvati precedenti vengono sostituiti dal nuovo mapping e la pratica torna a `InMobility`. Se la modifica viene rifiutata, i record `Pending` vengono eliminati e il piano precedente rimane operativo.

Questa è una scelta di rollback applicativo: il sistema ripristina la configurazione precedente mediante operazioni sui record. Non è lo stesso rollback tecnico di una transazione SQL fallita.

### 2.7 Rientro, Transcript e voti

Quando il soggiorno termina, lo studente porta la pratica a `Returned`. Può quindi caricare il Transcript of Records, registrato come `Document` di tipo `Transcript`, e compilare voto, lode e data per ogni esame del mapping.

L’invio al docente è consentito solo quando il Transcript esiste e tutti gli esami hanno voto e data. La pratica passa a `WaitingProfRecognition`; il docente verifica la documentazione e il riconoscimento accademico.

Nel codice attuale l’azione docente è applicata alla pratica e al documento Transcript nel loro insieme. Il modello contiene comunque uno stato per ogni `MappedExam`, quindi la struttura è predisposta a una valutazione analitica per singolo esame, che può essere aggiunta in una futura estensione.

### 2.8 Chiusura e storico

Dopo la valutazione docente la pratica raggiunge `WaitingOfficeRecognition`. L’ufficio può approvare e chiudere il procedimento portandolo a `Closed`, oppure rifiutarlo riportandolo a `Returned` con una motivazione.

Studente, docente e ufficio dispongono di viste storiche. Le pagine mostrano stato, istituzione, documenti, esami, voti, date e timeline ricostruite dai metadati disponibili.

### 2.9 Dashboard e funzioni aggiuntive

Il progetto estende la traccia con:

- dashboard differenziate per ruolo;
- archivio globale dello staff;
- gestione anagrafica di sedi, docenti e studenti;
- statistiche aggregate per anno, stato, periodo, corso, dipartimento e istituzione;
- esportazione client-side dei grafici in PDF;
- globo 3D con marker delle sedi partner;
- FAQ, linee guida, contatti e pagine legali;
- console tecnica per ispezione e pulizia dei dati.

---

## 3. Progettazione concettuale e logica della base di dati

### 3.1 Notazione utilizzata

La progettazione segue il formalismo del modello ad oggetti presentato durante il corso *Basi di Dati* a cura della Docente Prof. *Raffaetà*.

Nel modello ad oggetti:

- una classe è rappresentata da un rettangolo con nome e attributi;
- i tipi primitivi usati sono `int`, `real`, `bool`, `date` e `string`;
- `≪K≫` identifica una chiave;
- una linea etichettata rappresenta un’associazione;
- la freccia singola indica univocità nella direzione di lettura;
- un taglio sulla linea indica partecipazione parziale;
- il pallino nero indica sottoclassi disgiunte;
- la doppia freccia verso il supertipo indica copertura.

Nel modello relazionale:

- ogni rettangolo rappresenta una relazione;
- `≪PK≫` identifica la chiave primaria;
- `≪FK(Relazione)≫` identifica una chiave esterna;
- una freccia collega la relazione che contiene la FK con quella referenziata;
- le associazioni uno-a-molti vengono rappresentate inserendo una FK nella relazione dal lato molti;
- una gerarchia viene trasformata, in questo progetto, con partizionamento verticale.

Abbiamo diviso la progettazione concettuale dalla trasformazione logica: prima abbiamo descritto classi, attributi, associazioni e vincoli indipendentemente dal DBMS; poi prodotto relazioni, chiavi e riferimenti. Il progetto segue questa separazione.

### 3.2 Schema ad oggetti fornito

![Schema ad oggetti di OverseasHub](docs/immagini/schema-oggetti.jpeg)

Lo schema ad oggetti individua le seguenti classi:

| Classe | Significato |
| --- | --- |
| `Utenti` | Dati comuni di tutte le persone che accedono alla piattaforma. |
| `Studenti` | Specializzazione con matricola e corso di studio. |
| `Docenti` | Specializzazione con dipartimento e numero di ufficio. |
| `PersonaleOverseas` | Specializzazione con codice interno dell’ufficio. |
| `PraticheMobilita` | Procedimento amministrativo e accademico dello studente. |
| `IstitutiOspitanti` | Sedi partner tra cui lo studente può scegliere. |
| `Documenti` | Learning Agreement, modifiche e Transcript of Records. |
| `EsamiMappati` | Corrispondenza tra insegnamento estero e insegnamento locale. |

Le relazioni principali sono:

- uno studente presenta zero o più pratiche;
- un docente supervisiona zero o più pratiche;
- una pratica ha uno studente, un docente e un istituto;
- una pratica contiene zero o più documenti;
- una pratica prevede uno o più mapping di esami;
- `Studenti`, `Docenti` e `PersonaleOverseas` sono sottoclassi di `Utenti`.

La gerarchia degli utenti è rappresentata con partizionamento verticale. Le informazioni comuni rimangono nella superclasse `Utenti`, mentre ogni specializzazione conserva soltanto gli attributi propri. Le tre sottoclassi sono pensate come ruoli disgiunti nella registrazione applicativa.

### 3.3 Vincoli concettuali

I vincoli fondamentali sono:

1. ogni utente deve avere e-mail, password hash, nome, cognome e data di nascita;
2. e-mail, matricola e codice staff sono univoci;
3. ogni pratica deve riferire uno studente, un docente e un istituto esistenti;
4. ogni istituto selezionabile deve essere attivo;
5. una pratica ha un solo periodo previsto;
6. il rientro deve essere successivo all’arrivo;
7. gli intervalli dello stesso studente non devono sovrapporsi;
8. un Learning Agreement deve essere approvato dal docente prima della verifica staff;
9. il Transcript e i dati degli esami devono essere completi prima del riconoscimento;
10. la chiusura è consentita solo nell’ultima fase del workflow.

I primi vincoli sono rappresentati in parte dal database con `NOT NULL`, `UNIQUE`, chiavi esterne ed enum. I vincoli temporali e quelli dipendenti dallo stato vengono verificati nelle funzioni dei blueprint.

### 3.4 Trasformazione in schema relazionale

![Schema relazionale di OverseasHub](docs/immagini/schema-relazionale.jpeg)

Lo schema relazionale prodotto dal progetto contiene otto relazioni principali:

```text
USERS(
    user_id PK,
    email UNIQUE,
    password_hash,
    first_name,
    last_name,
    birth_date,
    street,
    city,
    zip_code,
    province,
    personal_phone
)

STUDENTS(
    user_id PK FK(USERS),
    matriculation_number UNIQUE,
    study_course
)

LECTURERS(
    user_id PK FK(USERS),
    department,
    office_number
)

OVERSEAS_STAFF(
    user_id PK FK(USERS),
    staff_code UNIQUE
)

HOST_INSTITUTIONS(
    institution_id PK,
    institution_name UNIQUE,
    country,
    city,
    latitude,
    longitude,
    website,
    is_active,
    university_logo
)

MOBILITY_APPLICATIONS(
    application_id PK,
    student_id FK(STUDENTS),
    lecturer_id FK(LECTURERS),
    institution_id FK(HOST_INSTITUTIONS),
    academic_year,
    expected_period,
    application_status,
    arrival_date,
    return_date,
    notes
)

DOCUMENTS(
    document_id PK,
    application_id FK(MOBILITY_APPLICATIONS),
    type,
    file_url,
    upload_date,
    edit_date,
    approval_status,
    rejection_reason
)

MAPPED_EXAMS(
    mapping_id PK,
    application_id FK(MOBILITY_APPLICATIONS),
    foreign_code,
    foreign_title,
    foreign_credits,
    local_code,
    local_title,
    local_credits,
    grade,
    honors,
    exam_date,
    status,
    is_active
)
```

### 3.5 Gerarchia degli utenti e partizionamento verticale

La trasformazione della gerarchia è il partizionamento verticale:

```text
USERS 1 ───── 0..1 STUDENTS
      1 ───── 0..1 LECTURERS
      1 ───── 0..1 OVERSEAS_STAFF
```

`students.user_id`, `lecturers.user_id` e `overseas_staff.user_id` sono contemporaneamente PK e FK verso `users.user_id`. Questa scelta evita la duplicazione dei dati anagrafici e mantiene una relazione referenziale forte. L’applicazione considera i profili mutuamente esclusivi; nel DDL non è però presente un vincolo globale che impedisca a uno stesso `user_id` di comparire in due tabelle di profilo. L’esclusività viene quindi garantita dalla logica di registrazione.

### 3.6 Relazioni della pratica

`MOBILITY_APPLICATIONS` contiene tre FK obbligatorie:

- `student_id` verso `STUDENTS`: chi presenta la pratica;
- `lecturer_id` verso `LECTURERS`: chi la segue dal punto di vista accademico;
- `institution_id` verso `HOST_INSTITUTIONS`: la destinazione della mobilità.

Le tre FK usano `ON DELETE RESTRICT`, perché una pratica storica non deve perdere i riferimenti ai propri attori. `DOCUMENTS` e `MAPPED_EXAMS` usano invece `ON DELETE CASCADE`: se una pratica viene eliminata, i record figli non possono restare orfani.

### 3.7 Tipi enumerati

Il DDL definisce quattro domini enumerati PostgreSQL:

```sql
CREATE TYPE expected_period_enum AS ENUM
    ('FirstSemester', 'SecondSemester', 'FullYear');

CREATE TYPE application_status_enum AS ENUM
    ('Draft', 'WaitingProf', 'WaitingOffice', 'PreDepartureOK',
     'InMobility', 'MobilityModificationPending', 'Returned',
     'WaitingProfRecognition', 'WaitingOfficeRecognition',
     'Closed', 'Cancelled');

CREATE TYPE doc_type_enum AS ENUM
    ('LA', 'LAModification', 'Transcript');

CREATE TYPE approval_status_enum AS ENUM
    ('Pending', 'Approved', 'Rejected');
```

Gli enum limitano i valori memorizzabili, ma non descrivono da soli quali transizioni siano ammesse. La macchina a stati è implementata nel codice Flask, con verifiche prima di ogni operazione.

### 3.8 DDL essenziale

Il database viene creato in PostgreSQL/pgAdmin 4 eseguendo il DDL fornito.

```sql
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
    latitude NUMERIC(9,6),
    longitude NUMERIC(9,6),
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
```

### 3.9 Normalizzazione e motivazione dello schema

Lo schema separa anagrafiche, profili, istituzioni, pratiche, documenti ed esami. Questa decomposizione riduce le ridondanze e rende possibile aggiornare un’istituzione o un utente senza ripetere lo stesso dato in tutte le pratiche.


Lo schema non conserva uno storico separato per ogni versione del mapping degli esami: nelle modifiche approvate i record precedenti vengono eliminati. I documenti, invece, possono rimanere come più righe associate alla stessa pratica. 

---

## 4. Query principali

Le funzioni Python usano SQLAlchemy ORM. Le query riportate qui sotto sono la formulazione SQL equivalente, utile per descrivere il comportamento al livello del DBMS. I nomi e i valori degli enum corrispondono al DDL PostgreSQL.

### 4.1 Istituzioni attive per la pagina pubblica

```sql
SELECT institution_id,
       institution_name,
       country,
       city,
       latitude,
       longitude,
       website,
       university_logo
FROM host_institutions
WHERE is_active = TRUE
  AND latitude IS NOT NULL
  AND longitude IS NOT NULL
ORDER BY country, institution_name;
```

La query alimenta l’elenco partner e i marker del globo. Il filtro delle coordinate evita di inviare al client sedi che non possono essere posizionate geograficamente.

### 4.2 Pratiche dello studente autenticato

```sql
SELECT ma.*,
       hi.institution_name,
       hi.country,
       hi.city,
       l.department
FROM mobility_applications AS ma
JOIN host_institutions AS hi
  ON hi.institution_id = ma.institution_id
JOIN lecturers AS l
  ON l.user_id = ma.lecturer_id
WHERE ma.student_id = :current_user_id
  AND ma.application_status <> 'Cancelled'
ORDER BY ma.application_id DESC;
```

Il parametro `:current_user_id` è valorizzato dal backend con l’utente autenticato. Il filtro è la protezione applicativa contro la visualizzazione delle pratiche di altri studenti.

### 4.3 Pratiche assegnate al docente in attesa di valutazione

```sql
SELECT ma.application_id,
       ma.student_id,
       ma.institution_id,
       ma.application_status,
       d.document_id,
       d.type,
       d.file_url,
       d.approval_status
FROM mobility_applications AS ma
LEFT JOIN documents AS d
  ON d.application_id = ma.application_id
 AND d.approval_status = 'Pending'
WHERE ma.lecturer_id = :lecturer_id
  AND ma.application_status IN (
      'WaitingProf',
      'MobilityModificationPending',
      'WaitingProfRecognition'
  )
ORDER BY ma.application_id DESC, d.document_id DESC;
```

La rotta docente controlla anche che la pratica richiesta per URL abbia lo stesso `lecturer_id` dell’utente corrente, evitando un accesso tramite un ID di un’altra pratica.

### 4.4 Pratiche da verificare dall’ufficio

```sql
SELECT ma.application_id,
       ma.application_status,
       ma.academic_year,
       s.user_id AS student_id,
       u.first_name,
       u.last_name,
       hi.institution_name,
       hi.country,
       hi.city
FROM mobility_applications AS ma
JOIN students AS s
  ON s.user_id = ma.student_id
JOIN users AS u
  ON u.user_id = s.user_id
JOIN host_institutions AS hi
  ON hi.institution_id = ma.institution_id
WHERE ma.application_status IN (
    'WaitingOffice',
    'WaitingOfficeRecognition'
)
ORDER BY ma.application_id ASC;
```

La query separa le verifiche amministrative pre-partenza da quelle successive al riconoscimento, utilizzando lo stato complessivo della pratica.

### 4.5 Tutti i documenti di una pratica con l’ultimo documento per tipo

```sql
SELECT d.document_id,
       d.type,
       d.file_url,
       d.upload_date,
       d.edit_date,
       d.approval_status,
       d.rejection_reason
FROM documents AS d
WHERE d.application_id = :application_id
  AND d.document_id = (
      SELECT MAX(d2.document_id)
      FROM documents AS d2
      WHERE d2.application_id = d.application_id
        AND d2.type = d.type
  )
ORDER BY d.type;
```

Il progetto utilizza spesso l’ordinamento decrescente per ottenere il documento più recente. La query esplicita la stessa intenzione per ogni tipo.

### 4.6 Esami ancora incompleti

```sql
SELECT mapping_id,
       application_id,
       foreign_code,
       local_code,
       grade,
       exam_date,
       status
FROM mapped_exams
WHERE application_id = :application_id
  AND status = 'Approved'
  AND (grade IS NULL OR exam_date IS NULL);
```

La rotta di invio al riconoscimento verifica che questa query non restituisca righe prima di spostare la pratica a `WaitingProfRecognition`.

### 4.7 Pipeline delle pratiche per stato

```sql
SELECT application_status,
       COUNT(*) AS number_of_applications
FROM mobility_applications
GROUP BY application_status
ORDER BY application_status;
```

Questa aggregazione alimenta il grafico degli stati della dashboard analytics. Il frontend raggruppa alcune categorie visuali, per esempio `WaitingProf`, `WaitingProfRecognition` e `MobilityModificationPending` nella pipeline docente.

### 4.8 Istituzioni più selezionate

```sql
SELECT hi.institution_name,
       hi.university_logo,
       COUNT(ma.application_id) AS applications_count
FROM host_institutions AS hi
JOIN mobility_applications AS ma
  ON ma.institution_id = hi.institution_id
GROUP BY hi.institution_id,
         hi.institution_name,
         hi.university_logo
ORDER BY applications_count DESC
LIMIT 5;
```

La query viene utilizzata dalla leaderboard dello staff. L’aggregazione avviene nel database e non trasferisce tutte le pratiche al browser.

### 4.9 Controllo di sovrapposizione delle date

```sql
SELECT application_id,
       institution_id,
       arrival_date,
       return_date
FROM mobility_applications
WHERE student_id = :student_id
  AND application_id <> COALESCE(:current_application_id, -1)
  AND application_status <> 'Cancelled'
  AND arrival_date IS NOT NULL
  AND return_date IS NOT NULL
  AND arrival_date <= :requested_return_date
  AND :requested_arrival_date <= return_date;
```

Se la query restituisce almeno una riga, gli intervalli si sovrappongono. Il codice esegue questo controllo in Python dopo aver recuperato le pratiche dello studente; la formulazione SQL chiarisce il predicato usato.


---

## 5. Principali scelte progettuali

### 5.1 Integrità dei dati

L’integrità è distribuita su tre livelli:

1. **Database:** PK, FK, `NOT NULL`, `UNIQUE`, enum, default e azioni `ON DELETE`.
2. **ORM:** relazioni SQLAlchemy, cascade `delete-orphan`, sessione e commit/rollback.
3. **Applicazione:** controlli su ruolo, proprietà, stato, date, documenti ed esami.

Le chiavi esterne impediscono riferimenti a studenti, docenti, istituti o pratiche inesistenti. `RESTRICT` protegge la storia delle pratiche; `CASCADE` rimuove documenti ed esami quando una pratica viene effettivamente eliminata.

Le operazioni composte usano `flush()` quando serve ottenere un identificatore senza chiudere la transazione e `commit()` solo dopo aver completato tutti i record collegati. In caso di eccezione viene eseguito `rollback()` per evitare una sessione parzialmente applicata.

Nel database di OverseasHub sono stati implementati diversi `trigger` per garantire l’integrità dei dati e impedire operazioni non coerenti con le regole del sistema. I controlli vengono eseguiti direttamente da PostgreSQL, in modo che alcuni vincoli fondamentali siano rispettati anche indipendentemente dai controlli già presenti nei blueprint.

#### Un utente può appartenere a un solo ruolo
Per mantenere una chiara distinzione tra i ruoli del sistema, è stato implementato un trigger che impedisce allo stesso utente di essere registrato contemporaneamente come studente, docente e personale Overseas. La funzione `check_ruolo_unico` controlla se lo `user_id` dell’utente è già presente in una delle altre tabelle di ruolo. Se il controllo risulta positivo, l’inserimento o la modifica vengono bloccati tramite un’eccezione. I trigger, eseguiti prima delle operazioni di inserimento o modifica nelle rispettive tabelle, garantiscono automaticamente il rispetto di questa regola.

```sql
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

CREATE TRIGGER trg_ruolo_studente BEFORE INSERT OR UPDATE ON students FOR EACH ROW EXECUTE FUNCTION check_ruolo_unico(); 
CREATE TRIGGER trg_ruolo_docente BEFORE INSERT OR UPDATE ON lecturers FOR EACH ROW EXECUTE FUNCTION check_ruolo_unico(); 
CREATE TRIGGER trg_ruolo_staff BEFORE INSERT OR UPDATE ON overseas_staff FOR EACH ROW EXECUTE FUNCTION check_ruolo_unico();
```

#### Controllo delle transizioni della pratica
Per garantire il corretto svolgimento del workflow di mobilità, è stato implementato un trigger che controlla le transizioni tra i diversi stati della pratica. La funzione `check_transizione_stato` confronta lo stato precedente con quello nuovo e permette solamente i passaggi previsti dalla macchina a stati dell’applicazione (come l’invio del Learning Agreement al docente, la verifica dell’Ufficio Overseas, l’avvio della mobilità, il rientro e il successivo riconoscimento degli esami). Se viene richiesta una transizione non prevista, ad esempio il passaggio diretto da `Draft` a `Closed`, l’operazione viene bloccata.

```sql
CREATE OR REPLACE FUNCTION check_transizione_stato() RETURNS TRIGGER AS $$ 
BEGIN 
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

CREATE TRIGGER trg_transizione_stato BEFORE UPDATE ON mobility_applications FOR EACH ROW EXECUTE FUNCTION check_transizione_stato();
```

#### Autorizzazione alla partenza solo con Learning Agreement e mapping validi
Per garantire che una pratica possa essere autorizzata alla partenza solo dopo il completamento della fase preliminare, la funzione `check_predeparture_ok` verifica che per la pratica esista un Learning Agreement approvato e almeno un mapping degli esami attivo. Se uno dei due requisiti non è rispettato, il passaggio di stato viene bloccato. Questo garantisce che una pratica non possa essere autorizzata dall’Ufficio Overseas senza la documentazione e il piano di studi necessari.

```sql
CREATE OR REPLACE FUNCTION check_predeparture_ok() RETURNS TRIGGER AS $$ 
BEGIN 
    IF NEW.application_status = 'PreDepartureOK' AND OLD.application_status <> 'PreDepartureOK' THEN 
        IF NOT EXISTS (
            SELECT 1 FROM documents 
            WHERE application_id = NEW.application_id AND type = 'LA' AND approval_status = 'Approved'
        ) THEN 
            RAISE EXCEPTION 'Impossibile autorizzare la partenza: Learning Agreement non approvato'; 
        END IF; 
        
        IF NOT EXISTS (
            SELECT 1 FROM mapped_exams 
            WHERE application_id = NEW.application_id AND status IN ('Pending', 'Approved') AND is_active = TRUE
        ) THEN 
            RAISE EXCEPTION 'Impossibile autorizzare la partenza: nessun mapping degli esami presente'; 
        END IF; 
    END IF; 
    
    RETURN NEW; 
END; 
$$ LANGUAGE plpgsql; 

CREATE TRIGGER trg_check_predeparture_ok BEFORE UPDATE ON mobility_applications FOR EACH ROW EXECUTE FUNCTION check_predeparture_ok();
```

#### Invio al riconoscimento solo con Transcript ed esami completi
Per garantire che la fase di riconoscimento degli esami inizi solamente quando sono disponibili tutte le informazioni necessarie, la funzione `check_invio_riconoscimento` verifica la presenza di un Transcript valido, di almeno un esame approvato e controlla che tutti gli esami approvati abbiano voto e data. Se uno di questi requisiti manca, il trigger impedisce l'avvio della fase di riconoscimento.

```sql
CREATE OR REPLACE FUNCTION check_invio_riconoscimento() RETURNS TRIGGER AS $$ 
BEGIN 
    IF NEW.application_status = 'WaitingProfRecognition' AND OLD.application_status <> 'WaitingProfRecognition' THEN 
        IF NOT EXISTS (
            SELECT 1 FROM documents 
            WHERE application_id = NEW.application_id AND type = 'Transcript' AND approval_status IN ('Pending', 'Approved')
        ) THEN 
            RAISE EXCEPTION 'Impossibile inviare la pratica al riconoscimento: Transcript mancante'; 
        END IF; 
        
        IF NOT EXISTS (
            SELECT 1 FROM mapped_exams 
            WHERE application_id = NEW.application_id AND status = 'Approved' AND is_active = TRUE
        ) THEN 
            RAISE EXCEPTION 'Impossibile inviare la pratica al riconoscimento: nessun esame approvato'; 
        END IF; 
        
        IF EXISTS (
            SELECT 1 FROM mapped_exams 
            WHERE application_id = NEW.application_id AND status = 'Approved' AND is_active = TRUE 
            AND (grade IS NULL OR grade = '' OR exam_date IS NULL)
        ) THEN 
            RAISE EXCEPTION 'Impossibile inviare la pratica al riconoscimento: voto o data mancanti'; 
        END IF; 
    END IF; 
    
    RETURN NEW; 
END; 
$$ LANGUAGE plpgsql; 

CREATE TRIGGER trg_check_invio_riconoscimento BEFORE UPDATE ON mobility_applications FOR EACH ROW EXECUTE FUNCTION check_invio_riconoscimento();
```

#### Chiusura della pratica solo con riconoscimento completo
Per impedire la chiusura di pratiche con dati di riconoscimento incompleti, è stato implementato un trigger che controlla il passaggio allo stato `Closed`. La funzione `check_chiusura_pratica` verifica che sia presente un Transcript valido, che esista almeno un esame approvato e che tutti gli esami approvati abbiano voto e data. Se i dati necessari al riconoscimento risultano incompleti, la chiusura viene bloccata.

```sql
CREATE OR REPLACE FUNCTION check_chiusura_pratica() RETURNS TRIGGER AS $$ 
BEGIN 
    IF NEW.application_status = 'Closed' AND OLD.application_status <> 'Closed' THEN 
        IF NOT EXISTS (
            SELECT 1 FROM documents 
            WHERE application_id = NEW.application_id AND type = 'Transcript' AND approval_status IN ('Pending', 'Approved')
        ) THEN 
            RAISE EXCEPTION 'Impossibile chiudere la pratica: Transcript mancante o rifiutato'; 
        END IF; 
        
        IF NOT EXISTS (
            SELECT 1 FROM mapped_exams 
            WHERE application_id = NEW.application_id AND status = 'Approved' AND is_active = TRUE
        ) THEN 
            RAISE EXCEPTION 'Impossibile chiudere la pratica: nessun esame approvato'; 
        END IF; 
        
        IF EXISTS (
            SELECT 1 FROM mapped_exams 
            WHERE application_id = NEW.application_id AND status = 'Approved' AND is_active = TRUE 
            AND (grade IS NULL OR grade = '' OR exam_date IS NULL)
        ) THEN 
            RAISE EXCEPTION 'Impossibile chiudere la pratica: voto o data mancanti'; 
        END IF; 
    END IF; 
    
    RETURN NEW; 
END; 
$$ LANGUAGE plpgsql; 

CREATE TRIGGER trg_check_chiusura_pratica BEFORE UPDATE ON mobility_applications FOR EACH ROW EXECUTE FUNCTION check_chiusura_pratica();
```

#### Una pratica può utilizzare solo istituzioni ospitanti attive
Per evitare che una pratica di mobilità venga associata a un’istituzione non più disponibile, la funzione `check_istituzione_attiva` verifica che l’`institution_id` associato alla pratica corrisponda a un record della tabella `host_institutions` con `is_active = TRUE`. Se l’istituzione risulta disattivata, la pratica viene bloccata. Questo garantisce che nuove pratiche o modifiche a pratiche esistenti possano utilizzare solamente istituzioni attualmente attive.

```sql
CREATE OR REPLACE FUNCTION check_istituzione_attiva() RETURNS TRIGGER AS $$ 
BEGIN 
    IF NOT EXISTS (
        SELECT 1 FROM host_institutions 
        WHERE institution_id = NEW.institution_id AND is_active = TRUE
    ) THEN 
        RAISE EXCEPTION 'Impossibile associare la pratica: istituzione ospitante non attiva'; 
    END IF; 
    
    RETURN NEW; 
END; 
$$ LANGUAGE plpgsql; 

CREATE TRIGGER trg_check_istituzione_attiva BEFORE INSERT OR UPDATE ON mobility_applications FOR EACH ROW EXECUTE FUNCTION check_istituzione_attiva();
```

### 5.2 Macchina a stati

Lo stato complessivo della pratica viene modellato con `application_status`.

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> WaitingProf: upload LA
    WaitingProf --> Draft: rifiuto docente
    WaitingProf --> WaitingOffice: approvazione docente
    WaitingOffice --> Draft: rifiuto ufficio
    WaitingOffice --> PreDepartureOK: verifica ufficio
    PreDepartureOK --> InMobility: date confermate e attivazione
    InMobility --> MobilityModificationPending: richiesta modifica LA
    MobilityModificationPending --> InMobility: approvazione o rifiuto docente
    InMobility --> Returned: fine mobilità
    Returned --> WaitingProfRecognition: transcript, voti e date completi
    WaitingProfRecognition --> Returned: rifiuto docente
    WaitingProfRecognition --> WaitingOfficeRecognition: approvazione docente
    WaitingOfficeRecognition --> Returned: rifiuto ufficio
    WaitingOfficeRecognition --> Closed: chiusura ufficio
    Draft --> Cancelled: cancellazione
```

Gli stati impediscono, per esempio, di caricare il Transcript prima del rientro o di aprire una modifica quando la pratica non è in mobilità. Le transizioni sono distribuite nelle rotte `student.py`, `lecturer.py` e `overseas_staff.py`.

Il modello prevede anche `Cancelled`, usato per escludere una pratica dalle viste attive. La cancellazione di una bozza è una cancellazione fisica; la chiusura ordinaria è invece una transizione a `Closed` che conserva la storia.

### 5.3 Ruoli e autorizzazioni

L’autorizzazione applicativa segue il principio di controllo del ruolo e della proprietà:

| Ruolo | Regola |
| --- | --- |
| Studente | Può accedere solo alle pratiche con `student_id` uguale al proprio ID. |
| Docente | Può visualizzare e valutare solo le pratiche con `lecturer_id` uguale al proprio ID. |
| Staff Overseas | Può consultare tutte le pratiche e gestire istituzioni, archivi e statistiche. |
| Admin tecnico | Ha una console diretta sui modelli per il testing. Deve essere protetto separatamente in ambiente reale. |

Le rotte operative usano `@login_required` e controllano `current_user.role`. La valutazione docente esegue anche il filtro sull’ID del docente, mentre lo staff usa un lock di riga durante la valutazione amministrativa.

La console `/admin_dashboard` è stata pensata come utility interna di sviluppo. Nel codice attuale non ha un decoratore di autenticazione o un controllo di ruolo. Per questo motivo non deve essere pubblicata senza aggiungere un’autorizzazione amministrativa dedicata.

### 5.4 Gestione degli allegati

I file non sono memorizzati come BLOB. Il backend:

1. riceve il file tramite una richiesta `multipart/form-data`;
2. normalizza il nome con `secure_filename`;
3. salva il file in `static/uploads/la`, `static/uploads/transcript` o `static/images/logo`;
4. registra nel database un URL o percorso;
5. conserva tipo, data, stato e motivazione.

Il limite globale `MAX_CONTENT_LENGTH` è pari a 16 MiB. I form HTML accettano PDF per i documenti; il backend deve comunque verificare estensione, MIME, dimensione e contenuto prima di una distribuzione pubblica.


### 5.5 Decisioni e storico dei documenti

Ogni documento ha `upload_date`, `edit_date`, `approval_status` e `rejection_reason`. Questa struttura consente di conservare più caricamenti associati alla stessa pratica, ma non introduce un numero di versione esplicito né un audit log separato.

Il campo `edit_date` viene usato per registrare la data della decisione docente o staff. Nel DDL è di tipo `DATE`; se si vuole conservare anche ora, minuto e secondo dovrebbe diventare `TIMESTAMP`.

### 5.6 Indici e performance

Le PK e i vincoli `UNIQUE` generano gli indici necessari per identificatori e unicità. Il DDL non dichiara indici aggiuntivi sulle FK o sui campi di ricerca più frequenti.

Le query statistiche usano `COUNT`, `GROUP BY`, `JOIN`, `ORDER BY` e `LIMIT`, riducendo il lavoro trasferito al browser. 

### 5.7 Concorrenza e transazioni

La valutazione staff usa `SELECT ... FOR UPDATE` tramite `with_for_update()`. Se due operatori tentano di gestire contemporaneamente la stessa pratica, il lock serializza l’accesso alla riga e riduce il rischio di due decisioni incompatibili.

Il lock è utile insieme al controllo dello stato: dopo aver ottenuto la riga, la rotta verifica che lo stato sia ancora `WaitingOffice` o `WaitingOfficeRecognition`. Non è un blocco globale delle letture.

### 5.8 Sicurezza applicativa

Sono presenti:

- hash delle password;
- token firmati e temporizzati per il reset;
- controllo dei ruoli;
- controllo della proprietà delle pratiche;
- nomi file sanificati;
- limite dimensionale delle richieste;
- header per ridurre la cache delle pagine riservate;
- messaggio uniforme per il recupero password, contro l’enumerazione delle e-mail.

Restano aspetti da rafforzare per un evoluzione del progetto:

- protezione CSRF per i form POST;
- controllo dell’accesso ai file caricati;
- autenticazione della console amministrativa;
- sostituzione dell’OTP stampato nel terminale con un servizio reale (Server Posta SMTP);
- validazione MIME e contenuto dei file.

### 5.9 Frontend e backend

Il frontend è server-rendered con Jinja e usa CSS e JavaScript vanilla. Le pagine condividono `base.html`, navbar, footer e modali. I form inviano POST alle rotte Flask; il JavaScript aggiunge wizard, calendari, filtri, grafici, ricerca locale e conferme.

La validazione client migliora l’usabilità ma non è considerata una barriera di sicurezza. Tutti i vincoli importanti vengono ripetuti nelle rotte Python.

---

## 6. Ulteriori informazioni

### 6.1 Tecnologie

| Tecnologia | Uso |
| --- | --- |
| Python | Linguaggio del backend e degli script di provisioning/testing. |
| Flask | Framework web, routing, template e application factory. |
| Flask-SQLAlchemy | Integrazione tra Flask e SQLAlchemy. |
| SQLAlchemy | ORM, query, relazioni e transazioni. |
| PostgreSQL | DBMS relazionale scelto per la base di dati. |
| Flask-Login | Sessione e protezione delle rotte. |
| Werkzeug | Hash password e sanificazione dei nomi file. |
| itsdangerous | Token firmati per il recupero password. |
| Jinja2 | Rendering HTML lato server. |
| Flatpickr | Calendari e selezione delle date nel frontend. |
| Chart.js | Grafici della dashboard statistiche. |
| jsPDF | Esportazione client-side del report analytics. |
| Three.js / Globe.gl | Globo interattivo delle istituzioni partner. |
| Font Awesome | Icone dell’interfaccia. |

Le versioni Python sono fissate in `requirements.txt`. Alcune librerie frontend vengono caricate da CDN nei template e quindi dipendono dalla disponibilità di rete.

### 6.2 Struttura del repository

```text
OverseasHub/
├── app/
│   ├── __init__.py
│   ├── models.py
│   ├── auth.py
│   ├── student.py
│   ├── lecturer.py
│   ├── overseas_staff.py
│   ├── admin.py
│   ├── templates/
│   └── static/
│       ├── css/
│       ├── js/
│       ├── data/
│       ├── images/
│       └── uploads/
├── config.py
├── run.py
├── requirements.txt
├── seed_db.py
├── heavy_seed.py
├── cleandb.py
├── test_db.py
├── backend.md
├── frontend.md
├── docs/immagini/
│   ├── schema-oggetti.jpeg
│   └── schema-relazionale.jpeg
└── RELAZIONE_PROGETTO.md
```

`seed_db.py` inserisce o aggiorna dati anagrafici di base senza creare pratiche transazionali. `heavy_seed.py` prepara un dataset più ampio per dashboard e grafici, ma esegue `drop_all()` e deve essere utilizzato solo in un database di sviluppo. `cleandb.py` svuota i dati con conferme interattive. `test_db.py` confronta schema ORM e schema fisico.

### 6.3 Avvio dell’applicazione

1. Creare un database PostgreSQL vuoto.
2. Eseguire il DDL definito nel progetto tramite pgAdmin 4 o `psql`.
3. Creare un ambiente virtuale Python.
4. Installare le dipendenze:

```bash
pip install -r requirements.txt
```

5. Configurare `.env` con credenziali, database, host e porta.
6. Caricare dati dimostrativi con `seed_db.py` oppure `heavy_seed.py` in ambiente di sviluppo.
7. Avviare:

```bash
python run.py
```

`run.py` costruisce l’applicazione tramite factory, esegue `db.create_all()` per creare eventuali tabelle mancanti e avvia il server Flask di sviluppo. `create_all()` non sostituisce le migrazioni: non modifica automaticamente una tabella già esistente.

### 6.4 Testing e limiti della verifica

Il progetto contiene `test_db.py` per controllare connessione e presenza delle tabelle. Non risulta un framework di test automatici per le transizioni o per le autorizzazioni; la verifica funzionale completa deve essere eseguita simulando almeno un flusso per ogni ruolo.

La relazione descrive il codice statico. Per la consegna è opportuno aggiungere:

- test di accesso con ruolo errato;
- test di ownership su ID di pratiche altrui;
- test per date sovrapposte;
- test per documenti mancanti o rifiutati;
- test per la chiusura senza Transcript o senza voti;
- test concorrenziale sulla valutazione staff;
- test di upload per estensione e dimensione.

### 6.5 Coerenza tra codice, DDL e relazione

Il file `app/models.py` descrive lo stesso schema del DDL, con enum PostgreSQL configurati tramite SQLAlchemy. Il DDL resta il riferimento esplicito per il database creato in pgAdmin 4.


---

## 7. Conclusioni

OverseasHub realizza una piattaforma coerente con lo scenario Overseas e copre il ciclo principale della mobilità: creazione della pratica, preparazione del Learning Agreement, verifica docente e staff, mobilità, modifica del piano, rientro, Transcript, voti e chiusura.

La progettazione utilizza un modello ad oggetti per descrivere il dominio e lo trasforma in un modello relazionale con partizionamento verticale degli utenti, chiavi esterne, enum e relazioni uno-a-molti. SQLAlchemy fornisce l’astrazione dal dialetto PostgreSQL, mentre la macchina a stati e i controlli dei blueprint mantengono il flusso applicativo.

Il progetto è esteso rispetto al nucleo minimo grazie a dashboard per ruolo, archivio globale, gestione delle sedi, statistiche, grafici, globo interattivo e documentazione tecnica. Per una versione finale orientata alla produzione andrebbero rafforzati autorizzazione della console admin, protezione CSRF e degli allegati, indici applicativi, test automatici.

---

## Appendice A – Contributo al progetto

I nomi sotto riportati sono ruoli segnaposto. Prima della consegna devono essere sostituiti con i nomi effettivi dei membri del gruppo.

### Componente A – Backend e modello dati

Si è occupato della progettazione e dell’implementazione del backend principale:

- definizione delle entità e delle relazioni;
- progettazione dello schema PostgreSQL;
- scrittura del DDL e configurazione del database in pgAdmin 4;
- implementazione dei modelli SQLAlchemy;
- gestione della registrazione, autenticazione e ruoli;
- implementazione delle rotte dello studente;
- gestione delle transazioni, dei commit e dei rollback;
- predisposizione dei dati dimostrativi e degli script di verifica.

### Componente B – Backend e workflow applicativo

Si è occupato del secondo nucleo backend e della logica del processo:

- implementazione della valutazione docente;
- implementazione della verifica dell’Ufficio Overseas;
- gestione delle transizioni della macchina a stati;
- gestione delle modifiche in itinere e del rollback applicativo;
- gestione di documenti, Transcript e mapping degli esami;
- implementazione di archivio, statistiche e gestione delle istituzioni;
- controllo dei vincoli di ruolo e proprietà delle pratiche;
- gestione della concorrenza nella valutazione amministrativa.

### Componente C – Collegamento backend/frontend e design frontend

Si è occupato dell’integrazione tra dati server e interfaccia:

- collegamento tra rotte Flask, template Jinja e form HTML;
- definizione della navigazione per ruolo;
- progettazione del design visuale glassmorphism e responsive;
- realizzazione di dashboard, wizard e modali;
- implementazione di validazioni client-side, calendari e filtri;
- integrazione di Chart.js, jsPDF, Flatpickr, Three.js e Globe.gl;
- gestione di upload, riepiloghi, timeline e feedback visuali;
- verifica della coerenza tra ID DOM, endpoint e variabili Jinja.

### Componente D – Documentazione, coordinamento e metodo di lavoro

Si è occupato della gestione complessiva del progetto e della sua presentazione:

- organizzazione delle attività e delle scadenze;
- definizione del modus operandi e delle priorità;
- coordinamento dei contributi backend e frontend;
- strutturazione della documentazione tecnica e della relazione;
- raccolta e verifica di DDL, schema ad oggetti e schema relazionale;
- descrizione delle scelte procedurali e progettuali;
- preparazione del materiale utile alla demo e alla consegna;
- controllo finale della coerenza tra requisiti, codice e documentazione.


---

## Appendice B – Avvio e verifica

### Verifica minima del database

```bash
python test_db.py
```

Lo script esegue `SELECT 1`, legge le tabelle del database tramite inspector SQLAlchemy e confronta il risultato con le tabelle definite nei modelli.

### Dataset dimostrativo

```bash
python seed_db.py
```

Inserisce o aggiorna utenti, profili e istituzioni di base.

```bash
python heavy_seed.py
```

Ricrea lo schema e inserisce un dataset più esteso per testare dashboard, statistiche e stati. Il comando elimina i dati presenti e deve essere usato esclusivamente in un database di sviluppo.
