# OverseasHub — Documentazione tecnica del backend

**Architettura, modello dei dati, flussi applicativi e glossari per file**  
Revisione: 21 settembre 2026

Questo documento riunisce gli appunti del progetto in una descrizione organica del backend di OverseasHub. Le descrizioni sono state confrontate con i file presenti nel progetto alla data di revisione. I glossari rimangono associati ai rispettivi file, così da collegare ogni concetto alla sua applicazione concreta.

Il perimetro comprende configurazione, avvio, modelli, autenticazione, moduli operativi e script di servizio. Template e risorse statiche sono descritti per il loro collegamento con il backend. Le verifiche sono basate sulla lettura del codice: non costituiscono un collaudo del database o dell'applicazione in esecuzione.

## Indice

1. [Finalità e architettura](#architettura)
2. [Struttura del progetto e nomi dei file](#struttura)
3. [Documentazione per file](#file)
   - [`.env`](#env)
   - [`config.py`](#config)
   - [`app/__init__.py`](#factory)
   - [`app/models.py`](#models)
   - [`app/auth.py`](#auth)
   - [`app/student.py`](#student)
   - [`app/lecturer.py`](#lecturer)
   - [`app/overseas_staff.py`](#staff)
   - [`app/admin.py`](#admin)
   - [`run.py`](#run)
   - [`test_db.py`](#test-db)
   - [`seed_db.py`](#seed)
   - [`heavy_seed.py`](#heavy-seed)
   - [`cleandb.py`](#clean-db)
   - [`requirements.txt`](#requirements)
   - [`.gitignore`](#gitignore)
4. [Ciclo di vita della mobilità](#workflow)
5. [Collegamento con template e dati statici](#frontend)
6. [Concetti trasversali e precisazioni tecniche](#precisazioni)
7. [Percorso di lettura per presentare il progetto](#presentazione)

<a id="architettura"></a>

## 1. Finalità e architettura

OverseasHub gestisce le pratiche di mobilità universitaria: dalla proposta del piano di studi al riconoscimento degli esami sostenuti all'estero. Il processo coinvolge tre attori:

| Attore | Responsabilità nel processo |
| --- | --- |
| Studente | Crea la pratica, associa gli esami, carica i documenti, gestisce le date e inserisce i risultati degli esami. |
| Docente referente | Valuta il Learning Agreement, le modifiche in itinere e il riconoscimento accademico al rientro. |
| Staff Overseas | Esegue la verifica amministrativa, gestisce le sedi e consulta anagrafiche, archivio e statistiche. |

L'applicazione è un **monolite modulare Flask**: un unico servizio web, suddiviso in Blueprint per area funzionale. La maggior parte delle rotte restituisce pagine HTML elaborate con Jinja; alcune risposte o variabili destinate al frontend utilizzano JSON. Non è quindi un backend costituito esclusivamente da API REST.

Le funzioni dei Blueprint svolgono sia il ruolo di controller HTTP sia una parte della logica applicativa. I modelli SQLAlchemy definiscono lo schema e le relazioni; PostgreSQL conserva i dati strutturati. I file caricati sono salvati nel filesystem, mentre nel database vengono registrati i relativi percorsi.

```mermaid
flowchart TD
    Browser[Browser: HTML, CSS e JavaScript] --> Flask[Applicazione Flask]
    Factory[create_app e Config] --> Flask
    Flask --> Auth[Autenticazione]
    Flask --> Student[Area studente]
    Flask --> Lecturer[Area docente]
    Flask --> Staff[Area ufficio]
    Flask --> Admin[Utility amministrazione DB]
    Auth --> ORM[Modelli e sessione SQLAlchemy]
    Student --> ORM
    Lecturer --> ORM
    Staff --> ORM
    Admin --> ORM
    ORM --> DB[(PostgreSQL)]
    Student --> Files[Filesystem: documenti]
    Staff --> Logos[Filesystem: loghi]
    Flask --> Templates[Template Jinja]
    Templates --> Browser
```

### Tecnologie impiegate

Le versioni riportate sono quelle dichiarate in `requirements.txt`, non una verifica dei pacchetti effettivamente installati.

| Tecnologia | Versione dichiarata | Impiego |
| --- | --- | --- |
| Flask | 3.1.3 | Routing HTTP, richieste, risposte e configurazione. |
| Flask-SQLAlchemy | 3.1.1 | Integrazione dell'ORM con il contesto Flask. |
| SQLAlchemy | 2.0.51 | Modelli, query, relazioni e transazioni. |
| Flask-Login | 0.6.3 | Gestione dell'utente autenticato e protezione delle rotte con login. |
| Werkzeug | 3.1.8 | Verifica delle password e trattamento dei nomi dei file. |
| itsdangerous | 2.2.0 | Token firmati con scadenza per il recupero della password. |
| python-dotenv | 1.2.3 | Caricamento della configurazione locale da `.env`. |
| psycopg2-binary | 2.9.12 | Driver di connessione a PostgreSQL. |
| Jinja2 | 3.1.6 | Generazione delle pagine HTML a partire dai template. |

Il percorso tipico di una richiesta è: **rotta → autenticazione e controlli applicativi → query o aggiornamenti → eventuale commit → template oppure redirect**. I messaggi `flash()` comunicano l'esito dell'operazione dopo il reindirizzamento.

<a id="struttura"></a>

## 2. Struttura del progetto e nomi dei file

La struttura seguente mette in evidenza i file rilevanti per il backend. Le directory di template e risorse grafiche sono raggruppate; il loro collegamento con le funzioni Python è descritto nella sezione 5.

```text
OverseasHub/
├── .env                         # Configurazione locale, esclusa da Git
├── .gitignore                   # Regole di esclusione dal versionamento
├── config.py                    # Configurazione Flask e PostgreSQL
├── run.py                       # Avvio e creazione iniziale delle tabelle
├── requirements.txt             # Dipendenze Python
├── test_db.py                   # Diagnostica della connessione e delle tabelle
├── seed_db.py                   # Inserimento/aggiornamento delle anagrafiche demo
├── heavy_seed.py                # Ricreazione dello schema e dati demo estesi
├── cleandb.py                   # Svuotamento dei record con conferme interattive
├── DOCUMENTAZIONE_BACKEND.md    # Questo documento
└── app/
    ├── __init__.py              # Application Factory e rotte pubbliche
    ├── models.py                # Otto modelli relazionali
    ├── auth.py                  # Registrazione, accesso, OTP, recupero e profilo
    ├── student.py               # Operazioni dello studente sulla mobilità
    ├── lecturer.py              # Valutazione accademica
    ├── overseas_staff.py        # Valutazione amministrativa, anagrafiche, statistiche
    ├── admin.py                 # Consultazione e cancellazione diretta dei record
    ├── templates/               # Pagine Jinja e componenti condivisi
    └── static/
        ├── css/                # Stili, compreso staff.css
        ├── js/                 # globe.js, home.js, main.js, modals.js
        ├── data/
        │   ├── departments.json
        │   └── exams_list.json
        ├── images/
        │   └── logo/           # Loghi delle istituzioni
        └── uploads/
            ├── la/             # Learning Agreement caricati
            └── transcript/     # Transcript caricati
```

### Nomi uniformati rispetto agli appunti

| Nome presente negli appunti | Nome nel progetto esaminato |
| --- | --- |
| `clean_db.py` | `cleandb.py` |
| `db_tester.py` | `test_db.py` |
| `admin_bp.py` | `app/admin.py`; `admin_bp` è il nome della variabile Blueprint. |
| `app/lecturer_bp.py` | `app/lecturer.py`; `lecturer_bp` è la variabile Blueprint. |
| `heavy _seed.py` | `heavy_seed.py` |
| `examlist.json` | `app/static/data/exams_list.json` |
| `global.js` nella struttura iniziale | La directory esaminata contiene `globe.js`, `home.js`, `main.js` e `modals.js`. |

L'eventuale file `overseas_hub.db` citato negli appunti non identifica il database configurato dal backend: `config.py` costruisce una connessione PostgreSQL. Le directory `venv/` e `__pycache__/` sono rispettivamente l'ambiente Python locale e la cache del bytecode, non moduli applicativi.

<a id="file"></a>

## 3. Documentazione per file

Ogni scheda descrive responsabilità, funzionamento, collegamenti e termini tecnici. Le osservazioni sull'implementazione indicano ciò che risulta dal codice corrente, distinguendolo dalle intenzioni espresse nei commenti originari.

<a id="env"></a>

### 3.1 `.env` — Parametri dell'ambiente

**Responsabilità.** Raccoglie i valori che dipendono dalla macchina o dall'ambiente di esecuzione. `config.py` ne richiede il caricamento con `load_dotenv()` usando un percorso relativo alla root del progetto. I valori reali del file non sono riportati in questa documentazione.

| Variabile letta dal codice | Utilizzo |
| --- | --- |
| `SECRET_KEY` | Firma dei dati di sessione e dei token del recupero password. |
| `DB_USER`, `DB_PASSWORD` | Credenziali di connessione al database. |
| `DB_HOST`, `DB_PORT` | Indirizzo e porta del server PostgreSQL. |
| `DB_NAME` | Nome del database da utilizzare. |
| `FLASK_DEBUG` | Attivazione del debug nel percorso di avvio di `run.py`. |
| `PORT` | Porta HTTP usata da `run.py`. |

La separazione tra codice e configurazione segue il principio di configurazione esterna comunemente associato alla metodologia Twelve-Factor App. Non dimostra, da sola, l'adozione di tutti i dodici fattori. `.gitignore` contiene la regola per escludere `.env` dal normale tracciamento dei nuovi file.

**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| Variabile d'ambiente | Parametro esterno al codice, letto con `os.getenv()`. |
| Hardcoding | Inserimento diretto di valori nel sorgente. I parametri operativi sono esternalizzati, ma il codice contiene comunque valori predefiniti e credenziali dimostrative nei seeder. |
| Segreto | Valore da non pubblicare, come una password del database o una chiave di firma. |
| Connection string / URI | Stringa che identifica dialetto, credenziali, host, porta e database. Non è una formula matematica. |
| Localhost / loopback | Nome o indirizzo che indica la macchina su cui gira il processo. |
| Porta | Numero che identifica un servizio di rete sul sistema; il valore predefinito usato qui per PostgreSQL è `5432`. |
| DBMS | Sistema che gestisce il database; in questo progetto è PostgreSQL. |
| Cookie signing | Firma dei dati conservati nel cookie: protegge dall'alterazione, ma non equivale a cifrarne il contenuto. |

<a id="config"></a>

### 3.2 `config.py` — Configurazione dell'applicazione

**Sorgente:** [config.py](config.py).

**Responsabilità.** Traduce i parametri dell'ambiente nella classe `Config`, poi caricata dall'Application Factory tramite `app.config.from_object()`.

Il modulo calcola `BASE_DIR`, carica `.env` e costruisce `SQLALCHEMY_DATABASE_URI`. Se `DB_PASSWORD` è vuota, produce una URI priva della componente password. I valori predefiniti comprendono host `localhost`, porta `5432`, utente `postgres` e database `overseashub_db`.

Imposta inoltre:

- `SQLALCHEMY_TRACK_MODIFICATIONS = False`, per disattivare il sistema aggiuntivo di segnalazione delle modifiche dell'estensione;
- `MAX_CONTENT_LENGTH = 16 * 1024 * 1024`, cioè **16 MiB per il corpo della richiesta**, non per ogni singolo file;
- `SECRET_KEY`, letta dall'ambiente con un valore di ripiego dichiaratamente destinato allo sviluppo.

Il limite di dimensione limita le richieste accettate dall'applicazione; non è una protezione completa contro ogni forma di sovraccarico.

**Collegamenti.** Utilizzato da `app/__init__.py`; influenza l'accesso al database, le sessioni e gli upload dei Blueprint.

**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| Classe di configurazione | Oggetto Python che raccoglie le impostazioni caricate nell'applicazione. |
| `python-dotenv` | Libreria che legge le coppie chiave-valore del file `.env`. |
| Fallback | Valore usato quando il parametro esterno non è disponibile. |
| Dialetto SQL | Adattamento delle operazioni SQLAlchemy al motore utilizzato, qui PostgreSQL. |
| Payload HTTP | Corpo di una richiesta, comprendente i dati dei form e degli upload. |
| MiB | Mebibyte, pari a 1.048.576 byte; il limite configurato vale 16.777.216 byte. |


<a id="factory"></a>

### 3.3 `app/__init__.py` — Application Factory

**Sorgente:** [app/__init__.py](app/__init__.py).

**Responsabilità.** Costruisce l'istanza Flask, inizializza le estensioni, registra i Blueprint e definisce le pagine pubbliche.

La funzione `create_app(config_class=Config)` esegue quattro passaggi:

1. Crea l'oggetto Flask e carica la configurazione.
2. Associa `db` e `login_manager` all'istanza tramite `init_app()`.
3. Registra i Blueprint `auth`, `student`, `admin`, `lecturer` e `overseas_staff`.
4. Registra l'hook sulle risposte e le rotte pubbliche.

Le estensioni sono dichiarate separatamente dall'istanza Flask e collegate dalla factory. Questo consente di creare applicazioni con configurazioni diverse, per esempio per lo sviluppo e per i test.

#### Identificazione dell'utente

`LoginManager` usa `auth.login` come destinazione per le richieste che richiedono autenticazione. La callback `load_user(user_id)` recupera un `User` dalla chiave salvata nella sessione. Flask-Login rende quindi disponibile `current_user` alle viste e ai template.

#### Header sulle risposte

L'hook `add_header()` inserisce direttive `Cache-Control`, `Pragma` ed `Expires` **se la risposta non contiene già `Cache-Control`**. La finalità è limitare la memorizzazione delle risposte, comprese quelle riservate. Non sostituisce i controlli di accesso lato server e non sovrascrive gli header già impostati.

#### Pagine pubbliche

| Metodo | Percorso | Funzione |
| --- | --- | --- |
| GET | `/` | `index()` |
| GET | `/terms` | `terms()` |
| GET | `/privacy` | `privacy()` |
| GET | `/faq` | `faq()` |
| GET | `/guidelines` | `guidelines()` |
| GET | `/office` | `office()` |

`index()` seleziona le istituzioni attive con latitudine e longitudine non nulle, converte le coordinate in numeri Python e serializza i dati con `json.dumps()`. Il template riceve sia la raccolta delle istituzioni sia `globe_data`, utilizzato dal frontend per il globo. Il filtro verifica la presenza delle coordinate, non i loro limiti geografici.

**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| Application Factory | Funzione che costruisce un'applicazione configurata, invece di fissarne la creazione direttamente nei moduli funzionali. |
| Package | Unità organizzativa importabile di Python. `__init__.py` identifica qui un package regolare. |
| Blueprint | Raccolta di rotte e altre registrazioni da collegare a un'applicazione Flask; non è un servizio indipendente. |
| Separazione delle responsabilità | Organizzazione del codice per funzioni distinte: configurazione, autenticazione, ruoli e dati. |
| Callback | Funzione registrata per essere richiamata dal framework; `load_user()` ne è un esempio. |
| Decoratore | Sintassi Python usata, tra l'altro, per registrare rotte e applicare `login_required`. |
| Hook `after_request` | Funzione eseguita sulla risposta prima dell'invio. È un hook Flask, non necessariamente un middleware WSGI separato. |
| HTTP Cache-Control | Header che comunica le politiche di memorizzazione della risposta. |
| JSON / serializzazione | Trasformazione di strutture dati in testo utilizzabile anche da JavaScript. JSON è uno dei formati possibili, non l'unico. |

<a id="models"></a>

### 3.4 `app/models.py` — Modello relazionale

**Sorgente:** [app/models.py](app/models.py).

**Responsabilità.** Definisce l'oggetto `db`, otto classi ORM, quattro enumerazioni e le relazioni che rappresentano il dominio della mobilità.

#### Entità e dati principali

| Classe / tabella | Chiave primaria | Contenuto e relazioni |
| --- | --- | --- |
| `User` / `users` | `user_id` | Email univoca, hash della password, nome, cognome, nascita, indirizzo e telefono. Collegamenti ai profili specifici. |
| `Student` / `students` | `user_id`, anche FK | Matricola univoca e corso di studio. Può avere più pratiche. |
| `Lecturer` / `lecturers` | `user_id`, anche FK | Dipartimento e ufficio. Può essere referente di più pratiche. |
| `OverseasStaff` / `overseas_staff` | `user_id`, anche FK | Codice staff univoco. Il modello non assegna ogni pratica a un singolo impiegato. |
| `HostInstitution` / `host_institutions` | `institution_id` | Nome univoco, paese, città, coordinate, sito, logo e flag `is_active`. |
| `MobilityApplication` / `mobility_applications` | `application_id` | Studente, docente, istituzione, anno accademico, periodo, stato, date e note. |
| `Document` / `documents` | `document_id` | Pratica, tipo, URL del file, date, stato di approvazione e motivazione del rifiuto. |
| `MappedExam` / `mapped_exams` | `mapping_id` | Pratica, esame estero e locale, crediti, voto, lode, data, stato e flag di attività. |

`User` include `UserMixin` e ridefinisce `get_id()` per restituire `user_id` come stringa, secondo l'interfaccia utilizzata da Flask-Login.

#### Utenti e profili: associazioni uno a uno

Ogni profilo usa una chiave primaria che è anche chiave esterna verso `users.user_id`. Il collegamento da `User` usa `uselist=False`. Si realizza quindi una **specializzazione relazionale con chiave condivisa**.

Questa scelta è assimilabile, sul piano concettuale, a una separazione dei dati comuni e specifici. Nel codice, però, `Student`, `Lecturer` e `OverseasStaff` ereditano da `db.Model`, non da `User`: non è configurata la joined-table inheritance polimorfica dell'ORM.

`User.role` è una property calcolata: restituisce `student`, `lecturer`, `overseas_staff` oppure `unknown`, in quest'ordine di verifica. Non esiste una colonna `role`. Lo schema non contiene un vincolo che imponga l'esclusività tra le tre tabelle di profilo: la creazione di un solo profilo è affidata alla logica applicativa.

```mermaid
erDiagram
    USER ||--o| STUDENT : "profilo"
    USER ||--o| LECTURER : "profilo"
    USER ||--o| OVERSEAS_STAFF : "profilo"
    STUDENT ||--o{ MOBILITY_APPLICATION : "presenta"
    LECTURER ||--o{ MOBILITY_APPLICATION : "segue"
    HOST_INSTITUTION ||--o{ MOBILITY_APPLICATION : "ospita"
    MOBILITY_APPLICATION ||--o{ DOCUMENT : "contiene"
    MOBILITY_APPLICATION ||--o{ MAPPED_EXAM : "include"
```

#### Enumerazioni

| Costante | Valori ammessi dichiarati |
| --- | --- |
| `EXPECTED_PERIOD_ENUM` | `FirstSemester`, `SecondSemester`, `FullYear` |
| `APPLICATION_STATUS_ENUM` | `Draft`, `WaitingProf`, `WaitingOffice`, `PreDepartureOK`, `InMobility`, `MobilityModificationPending`, `Returned`, `WaitingProfRecognition`, `WaitingOfficeRecognition`, `Closed`, `Cancelled` |
| `DOC_TYPE_ENUM` | `LA`, `LAModification`, `Transcript` |
| `APPROVAL_STATUS_ENUM` | `Pending`, `Approved`, `Rejected` |

I campi di stato limitano il vocabolario dei dati, ma non codificano da soli le transizioni ammesse: queste sono implementate nelle rotte. L'argomento `create_type=False` presente negli appunti e nel codice non significa «usa VARCHAR e CHECK». La selezione del tipo nativo dipende da `native_enum`; l'eventuale CHECK non nativo è un'impostazione distinta. [Riferimento: SQLAlchemy, tipo Enum](https://docs.sqlalchemy.org/en/20/core/type_basics.html#sqlalchemy.types.Enum).

#### Vincoli e cancellazioni

- Le FK dei profili verso `User` dichiarano `ON DELETE CASCADE`.
- Le FK di `MobilityApplication` verso studente, docente e istituzione dichiarano `ON DELETE RESTRICT`: una pratica conserva il riferimento ai suoi attori.
- Le FK di `Document` e `MappedExam` verso la pratica dichiarano `ON DELETE CASCADE`.
- Le relationship da `User` ai profili e dalla pratica ai documenti/esami hanno `cascade='all, delete-orphan'`, che governa le operazioni ORM.

Le cascate del database e quelle dell'ORM sono livelli distinti. Nessuna di queste dichiarazioni elimina automaticamente un PDF dal filesystem: agiscono sui record. Non è quindi corretto descrivere l'eliminazione di un utente come una cancellazione sempre possibile di tutte le sue pratiche.

`Document` e `MappedExam` dipendono dalla pratica per esistere, ma possiedono chiavi primarie proprie: «entità dipendenti» è più preciso di «entità deboli» nel senso formale del modello ER. Gli abbinamenti degli esami non hanno un vincolo UNIQUE composto che ne impedisca ogni possibile duplicazione.

**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| ORM | Mappatura tra classi/oggetti Python e tabelle/righe relazionali. |
| Primary Key, PK | Identificatore univoco e non nullo di una riga. |
| Foreign Key, FK | Vincolo che collega una riga a una chiave referenziata. `student_id` della pratica punta a `students.user_id`. |
| Relazione 1:1 | A un utente può corrispondere al massimo un record in ciascuna tabella di profilo. |
| Relazione 1:N | Una pratica può avere molti documenti ed esami mappati. |
| Multi-Table Inheritance | Termine degli appunti per la specializzazione. Qui è realizzata con associazioni tra classi distinte, non con ereditarietà ORM da `User`. |
| Integrità referenziale | Validità dei riferimenti fra tabelle, tutelata dalle FK e dalle loro azioni. |
| `RESTRICT` | Impedisce la cancellazione di una riga ancora referenziata dalla relazione interessata. |
| `CASCADE` | Propaga nel database una cancellazione ai record dipendenti indicati dal vincolo. |
| `delete-orphan` | Regola ORM che elimina un figlio rimosso dalla relazione con il genitore. |
| Entità autonoma / dipendente | Distinzione fra record come un'istituzione e record che richiedono una pratica, come un documento. |
| ENUM | Tipo che rappresenta un insieme finito di valori. Non sostituisce la logica del workflow. |
| Lazy loading | Caricamento di una relazione quando viene utilizzata. Nei cicli può comportare ulteriori query. |
| Property | Attributo calcolato; `role` viene determinato dalle relazioni, senza colonna dedicata. |

<a id="auth"></a>

### 3.5 `app/auth.py` — Identità, accesso e profilo

**Sorgente:** [app/auth.py](app/auth.py). **Blueprint:** `auth`, senza prefisso URL.

**Responsabilità.** Gestisce registrazione, verifica delle credenziali, simulazione OTP, recupero password, impostazioni personali e logout.

| Metodo | Percorso | Funzione |
| --- | --- | --- |
| POST | `/api/check-email` | `check_email()` |
| GET, POST | `/register` | `register()` |
| GET, POST | `/login` | `login()` |
| GET, POST | `/verify_otp` | `verify_otp()` |
| GET, POST | `/forgot_password` | `forgot_password()` |
| GET, POST | `/reset_password/<token>` | `reset_password(token)` |
| GET, POST | `/settings` | `settings()` |
| GET | `/logout` | `logout()` |

#### Registrazione e creazione dei profili

`register()` normalizza email e alcuni campi anagrafici, verifica i dati obbligatori, il formato dell'email, la conferma della password, l'età minima di 18 anni e l'eventuale CAP di cinque cifre. Controlla inoltre i dati specifici del ruolo: matricola e corso per lo studente, dipartimento per il docente, codice identificativo per lo staff.

L'inserimento coinvolge due tabelle nella stessa transazione: viene creato `User`, un `flush()` rende disponibile il suo ID e viene aggiunto il profilo corrispondente. Il `commit()` conclude il salvataggio; le eccezioni intercettate provocano `rollback()`.

La funzione `check_password_complexity()` richiede almeno otto caratteri, una maiuscola, una cifra e un carattere appartenente all'insieme speciale previsto dalla regex. È utilizzata nella registrazione, nel reset e nell'eventuale cambio password dalle impostazioni.

Il codice invoca `generate_password_hash(password)` senza specificare il metodo. Non impone quindi esplicitamente PBKDF2: per la serie Werkzeug 3.1 dichiarata nelle dipendenze, il metodo predefinito documentato è **scrypt**. Le verifiche di accesso usano `check_password_hash()`. [Riferimento: Werkzeug, Security Helpers](https://werkzeug.palletsprojects.com/en/stable/utils/#werkzeug.security.generate_password_hash).

#### Login e simulazione OTP

Dopo la verifica delle credenziali, lo studente viene autenticato con `login_user()`. Gli altri casi sono indirizzati a `/verify_otp`, conservando nella sessione `pending_user_id` e la preferenza relativa al login persistente.

La verifica genera un codice di sei cifre con `random.randint()`, lo salva nella sessione insieme al tempo di generazione e al contatore degli errori, e lo **stampa nel terminale**. La soglia temporale è di 300 secondi; la rotta rigenera il codice quando lo trova assente o scaduto. Al terzo errore rimuove l'identità in attesa e richiede un nuovo login: non applica un blocco permanente dell'account.

È una simulazione del percorso a due passaggi. Non è integrato un invio effettivo di email/SMS e non è una verifica di un secondo fattore indipendente. Con la configurazione Flask presente, i dati di sessione sono contenuti in un cookie firmato, leggibile dal client, non in una sessione server cifrata. Questo riguarda anche l'OTP salvato nella sessione. [Riferimento: Flask, Sessions](https://flask.palletsprojects.com/en/stable/quickstart/#sessions).

#### Recupero password e impostazioni

`forgot_password()` usa `URLSafeTimedSerializer` per firmare l'email con il salt dedicato al reset. Il collegamento viene stampato nel terminale. `reset_password()` valida la firma e impone `max_age=900`, quindi aggiorna l'hash se la nuova password supera i controlli. Non è previsto un archivio dei token utilizzati che li renda monouso prima della scadenza.

`settings()` aggiorna anagrafica, contatti e, facoltativamente, password. Verifica obbligatorietà dei campi principali, formato numerico del CAP e unicità dell'email.

`redirect_to_dashboard()` seleziona la destinazione in base al ruolo; il redirect organizza la navigazione, mentre l'autorizzazione deve essere verificata nelle rotte di destinazione. `/api/check-email` restituisce JSON sulla disponibilità dell'indirizzo.


**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| Autenticazione, AuthN | Verifica dell'identità tramite credenziali. |
| Autorizzazione, AuthZ | Verifica dei permessi richiesti per compiere un'azione o accedere a un dato. |
| RBAC | Controllo degli accessi basato sul ruolo; non coincide con il solo redirect alla dashboard. |
| Hashing della password | Derivazione unidirezionale usata per verificarla senza conservarla in chiaro. Non è cifratura reversibile. |
| Salt | Dato aggiuntivo nella derivazione dell'hash; nel serializer il salt identifica invece il contesto d'uso del token. |
| Regex | Espressione regolare usata per riconoscere vincoli testuali, come i requisiti della password. |
| OTP / 2FA | Codice temporaneo e autenticazione a due fattori. Qui è implementata una simulazione OTP a terminale. |
| TTL | Durata di validità prevista per un dato temporaneo. La soglia OTP è di 300 secondi. |
| Brute force | Ricerca per tentativi delle credenziali o del codice. Il contatore OTP limita questa procedura di verifica, non ogni possibile attacco all'accesso. |
| Enumerazione degli utenti | Deduzione dell'esistenza di un account dalle risposte dell'applicazione. |
| Token firmato | Payload con firma e informazioni temporali verificabili dal server; la firma non implica segretezza del contenuto. |
| ACID | Atomicità, coerenza, isolamento e durabilità delle transazioni. Il codice organizza le operazioni; le garanzie dipendono anche dal DBMS e dai vincoli. |
| Record orfano | Record privo della relazione necessaria alla sua funzione; la transazione di registrazione evita il salvataggio parziale di utente e profilo nei casi gestiti. |
| Endpoint JSON | Rotta che restituisce dati strutturati, come `/api/check-email`. |

<a id="student"></a>

### 3.6 `app/student.py` — Gestione della mobilità dello studente

**Sorgente:** [app/student.py](app/student.py). **Blueprint:** `student`. **Prefisso:** `/dashboard/studente`.

**Responsabilità.** Copre la preparazione della pratica, gli abbinamenti degli esami, gli upload, la gestione del soggiorno e la richiesta finale di riconoscimento.

I percorsi della tabella sono relativi al prefisso del Blueprint.

| Metodo | Percorso | Funzione |
| --- | --- | --- |
| GET | `/` | `dashboard()` |
| GET, POST | `/nuova-mobilita` | `new_mobility()` |
| GET, POST | `/modifica_pratica` | `edit_mobility()` |
| POST | `/upload-la` | `upload_la()` |
| POST | `/elimina-bozza` | `delete_draft()` |
| POST | `/conferma_date` | `confirm_dates()` |
| POST | `/attiva_mobilita` | `attiva_mobilita()` |
| POST | `/modifica_la` | `initiate_la_modification()` |
| POST | `/annulla_modifica_la` | `cancel_la_modification()` |
| POST | `/chiudi-mobilita` | `close_mobility()` |
| POST | `/upload-transcript` | `upload_transcript()` |
| GET, POST | `/valutazione_esami` | `valutazione_esami()` |
| POST | `/invia_riconoscimento` | `submit_recognition()` |
| GET | `/mie-pratiche` | `mie_pratiche()` |
| GET | `/sedi` | `sedi()` |

#### Accesso e proprietà dei dati

Tutte le rotte hanno `login_required`. Le query sulle pratiche combinano l'ID eventualmente ricevuto con `student_id == current_user.user_id`; molte rotte verificano anche esplicitamente il ruolo. Il controllo di proprietà è distinto dall'autenticazione: conoscere l'ID di una pratica non basta per selezionarla tramite queste query.

Alcune funzioni, in assenza di `application_id`, selezionano l'ultima pratica compatibile con lo stato richiesto. `delete_draft()` può invece selezionare tutte le bozze dello studente se non viene indicato un ID.

#### Creazione della pratica e del piano di studi

`new_mobility()` recupera le pratiche non annullate dello studente e costruisce dati di disponibilità per il form. Nel POST controlla l'ordine delle date e le sovrapposizioni con altri soggiorni; controlla inoltre i conflitti di semestre o anno intero nello stesso anno accademico.

Due intervalli inclusivi si sovrappongono quando:

```text
inizio_A <= fine_B AND inizio_B <= fine_A
```

La pratica viene inserita in stato `Draft`. Dopo `flush()`, il suo ID viene assegnato ai `MappedExam` creati dalle liste parallele ricevute dal form. `zip()` associa codice, titolo, crediti e corso locale; un solo `commit()` conclude l'inserimento. In questa funzione non è presente un blocco `try/except` complessivo con rollback esplicito, diversamente da altre rotte del modulo.

#### Modifiche in itinere

`initiate_la_modification()` porta una pratica da `InMobility` a `MobilityModificationPending`. `edit_mobility()` conserva gli esami `Approved`, elimina le precedenti proposte `Pending` e inserisce quelle nuove. Il docente può così confrontare piano vigente e proposta.

`cancel_la_modification()` elimina gli esami `Pending` e ripristina lo stato `InMobility`. Il ripristino riguarda la proposta degli esami e lo stato: non è uno storico versionato di tutti i campi della pratica, poiché le modifiche a date, note o referente non hanno una copia separata in queste funzioni.

#### Documenti, date e riconoscimento

`upload_la()` salva il file sotto `static/uploads/la/` e crea un `Document` di tipo `LA`. Per una bozza porta la pratica a `WaitingProf`; durante una modifica lascia lo stato `MobilityModificationPending`. `upload_transcript()` salva invece sotto `static/uploads/transcript/` e opera su pratiche `Returned`.

`confirm_dates()` verifica l'ordine delle date, il limite di 400 giorni e le sovrapposizioni. Il limite dei 400 giorni è presente in questa rotta, non in ogni funzione che può impostare date. `attiva_mobilita()` richiede lo stato `PreDepartureOK` e date presenti; `close_mobility()` porta da `InMobility` a `Returned`.

`valutazione_esami()` aggiorna voto, data e lode degli esami approvati. `submit_recognition()` verifica la presenza di voto e data per tali esami e blocca un precedente Transcript rifiutato prima di passare a `WaitingProfRecognition`. Il codice non impone, in questa rotta, l'esistenza di almeno un Transcript o di almeno un esame approvato.

`dashboard()` prepara `display_exams` selezionando proposte o esami approvati secondo lo stato. `mie_pratiche()` mostra lo storico, mentre `sedi()` restituisce le istituzioni attive e i dati JSON per la loro presentazione geografica.


**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| Data ownership | Associazione tra una pratica e lo studente che può gestirla. |
| IDOR | Accesso a un oggetto tramite un identificatore senza controllo dei permessi su quell'oggetto. I filtri per proprietario contrastano questo problema nelle query interessate. |
| Validazione server-side | Controllo eseguito nel backend, indipendentemente dalle restrizioni del form HTML. |
| Integrità temporale / overlap detection | Verifica della coerenza delle date e dell'intersezione fra soggiorni. |
| State guard | Condizione che ammette un'operazione soltanto in determinati stati della pratica. |
| Relazione 1:N | Collegamento fra una pratica e i suoi molteplici esami o documenti. |
| `zip()` | Iterazione parallela di sequenze; termina sulla più corta, quindi non verifica automaticamente che le liste abbiano uguale lunghezza. |
| Shadowing / record ombra | Conservazione delle proposte `Pending` accanto al piano `Approved` fino alla decisione. |
| `secure_filename()` | Normalizzazione del nome del file. Non ne verifica il contenuto e non ne garantisce l'unicità. |
| Path traversal | Manipolazione di un percorso per uscire dalla directory prevista; il trattamento del nome è una delle difese pertinenti. |
| Filesystem e BLOB | Due possibili sedi per i contenuti binari. Qui i file sono sul disco e il DB conserva URL; la scelta non rende i BLOB sbagliati in ogni progetto. |
| Logica a cascata | Propagazione o ordinamento delle cancellazioni sui dati dipendenti. In `delete_draft()` parte delle eliminazioni è esplicita. |
| List comprehension | Costruzione o filtraggio di una lista Python; l'accesso iniziale a una relationship lazy può comunque generare una query. |

<a id="lecturer"></a>

### 3.7 `app/lecturer.py` — Valutazione accademica

**Sorgente:** [app/lecturer.py](app/lecturer.py). **Blueprint:** `lecturer`. **Prefisso:** `/dashboard/docente`.

**Responsabilità.** Gestisce le decisioni del referente accademico in pre-partenza, durante le modifiche del piano e al rientro.

| Metodo | Percorso relativo | Funzione |
| --- | --- | --- |
| GET | `/` | `dashboard()` |
| POST | `/valuta/<int:app_id>` | `evaluate_application(app_id)` |
| GET | `/history` | `history()` |

La dashboard seleziona le pratiche assegnate al docente autenticato. Colloca fra quelle in attesa gli stati `WaitingProf`, `MobilityModificationPending` e `WaitingProfRecognition`; prepara `display_exams` e `old_exams` per il confronto tra proposta e piano valido. Le bozze ordinarie non sono mostrate, mentre quelle con un LA precedentemente rifiutato possono comparire nello storico della dashboard.

`evaluate_application()` sceglie l'ultimo documento `Pending` del tipo pertinente: `Transcript` per il riconoscimento, `LA` negli altri casi. Il comportamento previsto per i tre flussi è:

| Fase | Approvazione | Rifiuto |
| --- | --- | --- |
| Pre-partenza | La pratica passa a `WaitingOffice`. | La pratica torna a `Draft`. |
| Modifica in itinere | Se ci sono esami `Pending`, elimina i vecchi `Approved` e promuove i nuovi; torna a `InMobility`. | Elimina gli esami `Pending`, conserva il piano approvato e torna a `InMobility`. |
| Riconoscimento | La pratica passa a `WaitingOfficeRecognition`. | La pratica torna a `Returned`. |

Il rifiuto richiede una motivazione. Se il documento viene trovato, ne vengono aggiornati stato, data e, in caso di rifiuto, ragione con il prefisso `[BLOCCO DOCENTE]`. `commit()` conclude le modifiche; l'eccezione gestita provoca `rollback()`.

Il ripristino del piano dopo un rifiuto è un **rollback applicativo**: una decisione di business realizzata con nuove operazioni sul database. È diverso dal rollback tecnico invocato dopo un errore SQL. Dopo l'approvazione di una modifica, il vecchio insieme di esami viene eliminato fisicamente: non rimane uno storico completo di tutte le versioni.

**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| State machine / FSM | Modello del processo basato su stati e transizioni; qui realizzato con condizioni sul campo `application_status`. |
| Transizione | Passaggio della pratica da uno stato a un altro in risposta a un'azione. |
| Rollback applicativo | Ripristino di una situazione funzionale precedente, come il mantenimento del piano approvato. |
| Rollback DB | Annullamento delle modifiche non confermate della transazione tecnica. |
| Shadowing | Affiancamento di nuovi esami proposti a quelli già approvati. |
| Routing/presentazione basati sullo stato | Scelta delle informazioni mostrate in base alla fase della pratica. |
| Hard delete | Eliminazione fisica di record, usata per il piano sostituito o per le proposte scartate. |
| `abort(403)` | Interruzione della richiesta con risposta Forbidden; applicata a utenti con ruolo non ammesso. |
| List comprehension | Filtraggio in Python degli esami per costruire le raccolte destinate al template. |

<a id="staff"></a>

### 3.8 `app/overseas_staff.py` — Ufficio, anagrafiche e statistiche

**Sorgente:** [app/overseas_staff.py](app/overseas_staff.py). **Blueprint:** `overseas_staff`. **Prefisso:** `/dashboard/ufficio`.

**Responsabilità.** Esegue le valutazioni amministrative, presenta lo storico complessivo, gestisce le istituzioni e produce dati aggregati. Le rotte verificano autenticazione e ruolo `overseas_staff`.

| Metodo | Percorso relativo | Funzione |
| --- | --- | --- |
| GET | `/` | `dashboard()` |
| POST | `/valuta/<int:app_id>` | `evaluate_application(app_id)` |
| GET | `/archivio-globale` | `global_archive()` |
| GET | `/statistiche` | `global_statistics()` |
| GET | `/institutions` | `manage_institutions()` |
| POST | `/institutions/save` | `save_institution()` |
| POST | `/institutions/delete/<int:inst_id>` | `delete_institution(inst_id)` |
| POST | `/institutions/toggle/<int:inst_id>` | `toggle_institution(inst_id)` |
| GET | `/lecturers` | `manage_lecturers()` |
| POST | `/lecturers/save` | `save_lecturer_info()` |
| GET | `/students` | `manage_students()` |

#### Valutazione amministrativa e concorrenza

La dashboard recupera le pratiche `WaitingOffice` e `WaitingOfficeRecognition`. Nella valutazione, `with_for_update()` richiede un blocco sulla riga selezionata. Dopo il recupero, un controllo di stato respinge una pratica che non è più in attesa dell'ufficio.

L'approvazione iniziale porta a `PreDepartureOK` e promuove gli esami `Pending` ad `Approved`. L'approvazione del riconoscimento porta a `Closed`. Il rifiuto richiede una motivazione e riporta rispettivamente a `Draft` o `Returned`; il documento viene marcato `Rejected` con il prefisso `[BLOCCO UFFICIO]`.

Il lock coordina le scritture e le richieste di lock incompatibili sulla stessa riga fino al termine della transazione. Non blocca le normali letture concorrenti: non va descritto come un blocco generale di lettura e scrittura. [Riferimento: PostgreSQL, Row-Level Locks](https://www.postgresql.org/docs/current/explicit-locking.html#LOCKING-ROWS).

La chiusura aggiorna il modello locale. Nel file non è presente un'integrazione con un sistema esterno della carriera universitaria, anche se il messaggio di conferma usa l'espressione «voti inseriti in carriera».

#### Statistiche

`global_statistics()` impiega `count`, `distinct`, `group_by`, `join`, `order_by` e `limit` per ottenere:

- totale delle pratiche e numero di studenti distinti che vi compaiono;
- istituzioni attive e numero di docenti;
- distribuzione per stato, anno accademico e periodo;
- prime cinque istituzioni e primi cinque corsi per numero di pratiche;
- primi cinque dipartimenti dei referenti per carico di pratiche.

I risultati sono raccolti nel dizionario `analytics` e passati al template. Le aggregazioni vengono eseguite nel database; il codice Python prepara etichette e serie per i grafici.


#### Gestione delle anagrafiche

`save_institution()` inserisce o aggiorna un'istituzione, valida alcuni dati testuali e converte le coordinate in numeri. Il logo viene salvato nel filesystem; nel database viene conservato il percorso. `toggle_institution()` cambia `is_active`; `delete_institution()` permette la cancellazione solo se non risultano pratiche collegate, con ulteriore gestione degli errori di integrità.

La disattivazione nasconde una sede dalle liste delle nuove richieste mantenendone i riferimenti storici. Le pagine docenti e studenti effettuano join con `User` per mostrare l'anagrafica. È presente una rotta di modifica del docente, mentre per gli studenti il modulo espone la consultazione.



**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| Lock pessimistico | Blocco acquisito prima di completare una modifica, per coordinare transazioni concorrenti sulla risorsa. |
| Row-level lock / `FOR UPDATE` | Lock sulle righe selezionate, richiesto dalla valutazione amministrativa. |
| Race condition | Risultato dipendente dall'interleaving di operazioni concorrenti; lock e controllo dello stato limitano i conflitti nella valutazione. |
| Aggregazione | Calcolo riassuntivo su più righe, come `COUNT`. |
| `GROUP BY` | Raggruppamento che permette di calcolare un risultato per stato, anno, corso o altra categoria. |
| `JOIN` | Collegamento dei dati di tabelle diverse tramite una condizione relazionale. |
| KPI / analytics | Indicatori e analisi descrittive ricavati dai dati del sistema. |
| Soft delete / disattivazione | Mantenimento del record con un flag che ne limita l'uso operativo; qui `is_active=False`. |
| Hard delete | Eliminazione fisica, ammessa per una sede priva di pratiche collegate. |
| CRUD | Create, Read, Update, Delete. La copertura varia per entità: non tutte le anagrafiche hanno tutte le operazioni. |
| Path traversal | Uso di percorsi manipolati; il nome dei loghi viene trattato con `secure_filename()`. |

<a id="admin"></a>

### 3.9 `app/admin.py` — Utility di amministrazione del database

**Sorgente:** [app/admin.py](app/admin.py). **Blueprint:** `admin`. **Prefisso:** `/admin_dashboard`.

**Responsabilità.** Offre agli sviluppatori una vista delle otto tabelle e operazioni di cancellazione del singolo record o di tutte le righe di una tabella. Il modulo implementa lettura e cancellazione, non un CRUD completo.

| Metodo | Percorso relativo | Funzione |
| --- | --- | --- |
| GET | `/` | `view_db()` |
| POST | `/delete/<string:table_name>/<int:record_id>` | `delete_record(table_name, record_id)` |
| POST | `/clear_table/<string:table_name>` | `clear_table(table_name)` |

`MODEL_REGISTRY` associa nomi ammessi alle classi ORM. La selezione del modello avviene tramite questo dizionario, senza interpolare un nome di tabella arbitrario in SQL.

`view_db()` carica tutte le righe delle otto entità e le passa a `db_admin.html`. `delete_record()` recupera un oggetto e usa `db.session.delete()`. `clear_table()` usa invece `query.delete()`, cioè una cancellazione massiva SQL. Il secondo percorso non esegue le cascate ORM oggetto per oggetto: restano rilevanti le FK e le azioni configurate nel database.

`IntegrityError` viene intercettato nel percorso massivo per mostrare un messaggio sui vincoli. Le altre eccezioni gestite provocano rollback e messaggi di esito. Nel percorso singolo, il `get_or_404()` è all'interno di un `except Exception` ampio: un record assente può quindi essere trasformato in messaggio e redirect invece di arrivare al client come normale risposta 404.

**Ambito effettivo.** Le rotte del modulo non hanno `login_required` né un controllo del ruolo. La dicitura «utility interna» nei commenti ne esprime la finalità, ma non ne limita tecnicamente l'accesso. L'Application Factory registra questo Blueprint senza una condizione per l'ambiente di sviluppo.

**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| Feedback visivo | Consultazione immediata dei dati per comprendere gli effetti delle operazioni durante lo sviluppo. |
| Registry Pattern | Dizionario centrale che permette di selezionare una classe a partire da un nome ammesso. |
| Rotta dinamica | Percorso con parametri, come nome della tabella e ID del record. |
| CRUD | Famiglia delle quattro operazioni fondamentali; qui sono esposte Read e Delete. |
| Bulk delete | Cancellazione massiva tramite SQL, distinta dalla cancellazione ORM di singoli oggetti. |
| DML e TRUNCATE | `DELETE` manipola le righe; `TRUNCATE` è un comando diverso, non usato in questo modulo. Non va assunto un reset automatico degli ID. |
| Integrità referenziale | Regole che determinano se una cancellazione è consentita, propagata oppure bloccata. |
| RBAC | Controllo per ruolo, menzionato nei commenti del modulo ma non applicato alle sue rotte. |
| Flash | Messaggio conservato per essere visualizzato nella successiva risposta che lo recupera. |

<a id="run"></a>

### 3.10 `run.py` — Avvio dell'applicazione

**Sorgente:** [run.py](run.py).

**Responsabilità.** Espone l'oggetto Flask `app`, inizializza le tabelle mancanti e, quando eseguito direttamente, avvia il server integrato di sviluppo.

All'importazione viene chiamata `create_app()`. Subito dopo, un contesto `app.app_context()` permette a `db.create_all()` di operare sul database configurato. Queste istruzioni sono esterne al blocco `if __name__ == '__main__'`: avvengono quindi anche quando il modulo viene importato.

Il blocco finale legge `FLASK_DEBUG` e `PORT` e chiama `app.run(host='0.0.0.0', ...)`. Il debug è attivo per impostazione predefinita; la porta di ripiego è `5000`. Il binding riguarda tutte le interfacce IPv4, ma la raggiungibilità dipende anche da firewall e configurazione di rete.

`create_all()` crea le tabelle mancanti descritte dai modelli caricati. Non aggiorna automaticamente la struttura delle tabelle già esistenti e non sostituisce un sistema di migrazioni. Il file espone un'applicazione WSGI; `app.run()` avvia però il server di sviluppo Flask. [Riferimento: Flask, avvio e server di sviluppo](https://flask.palletsprojects.com/en/stable/quickstart/#a-minimal-application).

**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| Entry point | Punto di ingresso per avviare il programma. |
| WSGI | Interfaccia standard fra applicazioni web Python e server WSGI. Un reverse proxy non coincide necessariamente con un server WSGI. |
| Application Factory | Funzione `create_app()` richiamata per costruire l'istanza. |
| Application context | Contesto che rende disponibili l'app corrente e le estensioni anche fuori da una richiesta HTTP. |
| DDL | Operazioni sulla struttura del database, come creazione o eliminazione di tabelle. |
| Main guard | Condizione `if __name__ == '__main__'`, che distingue l'esecuzione diretta dall'importazione. |
| Variabile d'ambiente | Configurazione esterna usata qui per debug e porta. |
| Binding | Associazione del server a interfaccia e porta. `127.0.0.1` limita al loopback; `0.0.0.0` indica tutte le interfacce IPv4. |
| Migrazione | Modifica versionata dello schema esistente. Nel progetto esaminato non è presente una configurazione di migrazioni. |

<a id="test-db"></a>

### 3.11 `test_db.py` — Diagnostica della connessione

**Sorgente:** [test_db.py](test_db.py). Negli appunti è indicato anche come `db_tester.py`.

**Responsabilità.** Controlla la possibilità di interrogare PostgreSQL ed elenca le tabelle visibili, senza creare tabelle né modificare i record.

`test_connection()` costruisce l'applicazione e ne apre il contesto. Esegue `db.session.execute(text('SELECT 1'))` per controllare la connessione, poi usa `inspect(db.engine).get_table_names()` per ottenere i nomi delle tabelle. Termina con codice `0` se ne trova almeno una; usa `1` se non ci sono tabelle o intercetta un `SQLAlchemyError`.


**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| Script diagnostico | Programma di supporto che aiuta a isolare problemi di configurazione o accesso ai dati. |
| Health check / ping | Controllo di raggiungibilità; qui è realizzato con `SELECT 1`. |
| Raw SQL | Istruzione SQL scritta esplicitamente, racchiusa in `text()`. |
| Introspezione / reflection | Lettura della struttura del database già esistente; qui limitata ai nomi delle tabelle. |
| Metadati | Informazioni sulla struttura, distinte dai record applicativi. |
| Engine | Componente SQLAlchemy che gestisce connessioni, pool e dialetto. |
| Session | Unità di lavoro ORM che gestisce gli oggetti e le operazioni transazionali. È distinta dalla sessione utente Flask. |
| Read-only / DQL | Consultazione senza operazioni di inserimento, aggiornamento o cancellazione. |
| Exit code | Risultato numerico del processo, utilizzabile da un eventuale sistema di automazione. |
| `.env` | Sorgente locale dei parametri di connessione che lo script suggerisce di controllare in caso di errore. |

<a id="seed"></a>

### 3.12 `seed_db.py` — Anagrafiche dimostrative

**Sorgente:** [seed_db.py](seed_db.py).

**Responsabilità.** Inserisce o aggiorna una base di utenti e istituzioni utile a provare il flusso dell'applicazione partendo dalle anagrafiche. Non crea pratiche di mobilità, documenti o esami.

| Funzione | Criterio di ricerca | Comportamento |
| --- | --- | --- |
| `upsert_user(email, **kwargs)` | Email dell'utente | Aggiorna gli attributi oppure crea `User`, quindi esegue `flush()`. |
| `upsert_profile(model_class, user_id, **kwargs)` | ID condiviso con l'utente | Aggiorna oppure inserisce il profilo specifico. |
| `upsert_institution(name, **kwargs)` | Nome dell'istituzione | Aggiorna oppure inserisce la sede. |
| `populate_database()` | Insieme dei dati demo | Esegue il popolamento e conferma le modifiche. |

Le funzioni seguono lo schema applicativo **cerca → aggiorna oppure inserisci**. Non utilizzano un'istruzione PostgreSQL nativa `ON CONFLICT`. `flush()` consente di ottenere l'ID del nuovo utente prima di collegare il profilo, senza concludere la transazione.

Il dataset previsto comprende **3 studenti, 3 docenti, 3 membri dello staff e 16 istituzioni**. La procedura genera un hash per la password dimostrativa, richiama le funzioni di inserimento/aggiornamento e infine esegue `commit()`. Gli errori SQLAlchemy intercettati provocano rollback e uscita con codice `1`.

**Significato dell'idempotenza.** Le esecuzioni sequenziali riutilizzano le chiavi logiche delle anagrafiche e non aggiungono duplicati per quelle stesse chiavi. Non producono necessariamente un database identico byte per byte: il nuovo hash con salt può cambiare, i dati delle anagrafiche corrispondenti vengono sovrascritti e le password demo vengono reimpostate. I dati estranei al dataset non vengono eliminati; il database risultante è privo di pratiche soltanto se lo era già.

**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| Seeding / provisioning | Preparazione dei dati iniziali necessari a usare o dimostrare l'applicazione. |
| Idempotenza | Ripetibilità senza duplicazione delle entità individuate dalle stesse chiavi logiche; con le precisazioni sugli aggiornamenti indicate sopra. |
| Upsert | Operazione di inserimento oppure aggiornamento; qui composta da query e logica Python. |
| Chiave logica | Attributo usato per riconoscere un'entità, come email o nome della sede. |
| ORM / SQLAlchemy | Accesso alle tabelle attraverso classi e oggetti Python. |
| Transazione | Insieme di modifiche confermate o annullate come unità. |
| Commit | Conclusione positiva della transazione con conferma delle modifiche. |
| Rollback | Annullamento delle modifiche non confermate dopo un errore. |
| Flush | Invio delle modifiche pendenti al database, utile per ottenere gli ID; non conclude la transazione. |
| Hashing | Derivazione delle credenziali da memorizzare, senza salvataggio della password in chiaro nella tabella. |
| Flask / application context | Framework e contesto usati per richiamare l'infrastruttura dell'app da uno script. |
| Blueprint | Modulo di rotte registrato dalla factory; lo script riutilizza l'applicazione ma non esegue il flusso dei form web. |

<a id="heavy-seed"></a>

### 3.13 `heavy_seed.py` — Dataset dimostrativo esteso

**Sorgente:** [heavy_seed.py](heavy_seed.py).

**Responsabilità.** Ricrea lo schema mappato e genera dati sintetici più numerosi, utili a esplorare dashboard, archivi e grafici.

**Effetto della procedura:** esegue `db.drop_all()` e `db.create_all()` prima del popolamento. Elimina quindi le tabelle mappate e i relativi dati; diversamente da `cleandb.py`, non richiede conferme interattive. Il successivo `db.session.rollback()` non garantisce il recupero dei dati eliminati dalle precedenti operazioni sullo schema.

Le liste di nomi, città, dipartimenti, corsi ed esami sono il vocabolario della generazione casuale. `generate_full_user()` costruisce l'utente e ne ottiene l'ID con `flush()`. `generate_coherent_dates()` sceglie date in intervalli coerenti con il semestre o l'anno intero; `HISTORY_PROFILES` seleziona combinazioni di anni accademici e periodi.

La procedura crea **3 membri dello staff, 7 docenti, 35 studenti e 16 istituzioni**. Per ciascuno studente genera una o due pratiche, quindi **da 35 a 70 pratiche**, con un numero di esami dipendente dal catalogo del corso.

Per le fasi previste vengono aggiunti metadati dei documenti; `file_url='#'` è un segnaposto e non crea alcun PDF. Nelle fasi finali vengono generati anche voti, date d'esame e possibili lodi.


Il file costituisce un generatore di scenari dimostrativi, non una prova della correttezza del workflow né un benchmark di prestazioni.

**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| Mock data | Dati sintetici usati per esplorare il comportamento dell'applicazione. |
| Factory function | Funzione che costruisce oggetti configurati; qui `generate_full_user()`. |
| Foreign Key | Collegamento che richiede di creare prima i record referenziati, per esempio l'utente prima del profilo. |
| Relazione 1:1 | Legame a chiave condivisa fra utente e singolo profilo. |
| DDL / `drop_all()` | Eliminazione delle strutture mappate, distinta dal cascade delete dei record. |
| Cascade delete | Propagazione di una cancellazione fra righe; non è il nome corretto dell'intera operazione `drop_all()`. |
| List / dictionary comprehension | Sintassi di costruzione delle collezioni; il catalogo viene filtrato per corso tramite list comprehension. |
| Hash collision | Uguaglianza di hash derivati da input diversi. Riutilizzare deliberatamente un hash demo non è una collisione. |
| State machine | Processo che il dataset cerca di rappresentare; l'inserimento diretto non ne esegue le transizioni. |
| Determinismo | Riproducibilità degli stessi risultati con gli stessi ingressi e stato iniziale. |

<a id="clean-db"></a>

### 3.14 `cleandb.py` — Svuotamento dei record

**Sorgente:** [cleandb.py](cleandb.py). Negli appunti è indicato anche come `clean_db.py`.

**Responsabilità.** Elimina i record delle otto tabelle mantenendone la struttura. La funzione principale è `wipe_database()`.

Prima di creare l'applicazione richiede una frase di conferma e due ulteriori risposte affermative. Queste verifiche riducono l'esecuzione accidentale; la frase è contenuta nel sorgente e non costituisce un sistema di autenticazione amministrativa.

Le cancellazioni massive sono ordinate in base alle dipendenze:

```text
MappedExam → Document → MobilityApplication → HostInstitution
           → Student → Lecturer → OverseasStaff → User
```

Le entità che fanno riferimento ad altre vengono eliminate prima dei relativi genitori. Il codice usa `query.delete()`, non `DROP TABLE` né `TRUNCATE`. Un solo `commit()` conferma lo svuotamento; in caso di eccezione viene eseguito `rollback()`.

La procedura non elimina PDF o loghi dal filesystem e non contiene istruzioni esplicite per reimpostare le sequenze degli identificatori.

**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| Wipe | Svuotamento completo dei dati interessati dalla procedura. |
| Conferma multipla | Passaggi interattivi che aiutano a evitare avvii accidentali. |
| Ordine delle dipendenze | Cancellazione dei record figli prima dei genitori a cui fanno riferimento. |
| Entità foglia / radice | Record più dipendenti, come gli esami, e record di base, come gli utenti. |
| DML / `DELETE` | Modifica delle righe che conserva la definizione delle tabelle. |
| Atomicità | Conferma dell'intero insieme di cancellazioni oppure annullamento delle modifiche non confermate. |
| Integrità referenziale | Coerenza delle FK che l'ordine di cancellazione intende rispettare. |
| Rollback | Annullamento della transazione in caso di errore. |

<a id="requirements"></a>

### 3.15 `requirements.txt` — Dipendenze Python

**Sorgente:** [requirements.txt](requirements.txt).

**Responsabilità.** Elenca i pacchetti necessari con versioni esplicite. Comprende le librerie principali riportate nella sezione 1 e dipendenze di supporto come Click, Blinker, MarkupSafe, Greenlet, Colorama e typing_extensions.

La notazione `pacchetto==versione` fissa la versione richiesta. Facilita l'allineamento degli ambienti, ma non descrive da sola sistema operativo, versione dell'interprete, configurazione PostgreSQL o tutti gli elementi di un ambiente riproducibile. Nel file non sono elencati un framework di test, un sistema di migrazioni o un server WSGI aggiuntivo.

**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| Dipendenza | Libreria esterna necessaria al software. |
| Version pinning | Indicazione di una versione specifica mediante `==`. |
| Dipendenza transitiva | Libreria utilizzata da un'altra libreria, anche se non importata direttamente dall'applicazione. |
| Driver DB | Componente che comunica con il database; qui `psycopg2`. |
| Ambiente virtuale | Ambiente Python separato che contiene le dipendenze del progetto. |

<a id="gitignore"></a>

### 3.16 `.gitignore` — Esclusioni dal versionamento

**Sorgente:** [.gitignore](.gitignore).

**Responsabilità.** Definisce quali file non aggiungere normalmente al repository: ambiente virtuale, cache Python, file `.db`, `.env`, directory `uploads/` e `instance/`, oltre ai file di sistema indicati.

Le regole mantengono separati sorgenti, artefatti locali e configurazione. Non cancellano la cronologia e non rimuovono automaticamente dal tracciamento file già aggiunti a Git. La regola `uploads/` non equivale inoltre a un'esclusione generale di tutte le immagini: i loghi sono salvati in una directory diversa.

**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| Versionamento | Registrazione delle revisioni dei file sorgente con Git. |
| File tracciato | File già presente nell'indice o nella storia del repository. |
| Pattern di esclusione | Regola per individuare file o directory da ignorare. |
| Artefatto generato | File prodotto dall'esecuzione o dagli strumenti, come il bytecode Python. |
| `__pycache__` | Directory che conserva file compilati `.pyc`, ricreabili dall'interprete. |

<a id="workflow"></a>

## 4. Ciclo di vita della mobilità

La pratica è l'unità centrale del processo. I tre Blueprint operativi ne modificano `application_status`; documenti ed esami hanno stati separati. L'approvazione di un PDF, l'approvazione degli esami e lo stato della pratica non sono quindi lo stesso dato.

### 4.1 Percorso principale

```mermaid
flowchart LR
    Draft -->|LA caricato| WaitingProf
    WaitingProf -->|Docente approva| WaitingOffice
    WaitingOffice -->|Ufficio approva| PreDepartureOK
    PreDepartureOK -->|Studente attiva| InMobility
    InMobility -->|Studente conclude| Returned
    Returned -->|Invio riconoscimento| WaitingProfRecognition
    WaitingProfRecognition -->|Docente approva| WaitingOfficeRecognition
    WaitingOfficeRecognition -->|Ufficio approva| Closed
```

Il diagramma rappresenta il percorso applicativo previsto. Le verifiche degli ingressi e degli stati non sono uniformi in tutte le rotte: i limiti specifici sono descritti nelle schede dei moduli.

| Stato iniziale | Azione e responsabile | Stato risultante | Effetto principale |
| --- | --- | --- | --- |
| Nessuna pratica | Studente: creazione | `Draft` | Inserisce pratica ed esami proposti. |
| `Draft` | Studente: upload LA | `WaitingProf` | Aggiunge un documento `LA` in stato `Pending`. |
| `WaitingProf` | Docente: approvazione | `WaitingOffice` | Approva il documento selezionato, se presente; gli esami iniziali restano in attesa dell'ufficio. |
| `WaitingOffice` | Ufficio: approvazione | `PreDepartureOK` | Promuove gli esami `Pending` ad `Approved`. |
| `PreDepartureOK` | Studente: conferma delle date | `PreDepartureOK` | Salva le date dopo i controlli della rotta. |
| `PreDepartureOK` | Studente: attivazione | `InMobility` | Richiede la presenza delle date. |
| `InMobility` | Studente: conclusione soggiorno | `Returned` | Apre la fase di riconoscimento. |
| `Returned` | Studente: upload Transcript e compilazione voti | `Returned` | Memorizza documento, voti, date d'esame e lodi. |
| `Returned` | Studente: invio riconoscimento | `WaitingProfRecognition` | Controlla la completezza dei voti degli esami approvati. |
| `WaitingProfRecognition` | Docente: approvazione | `WaitingOfficeRecognition` | Invia la pratica alla verifica amministrativa finale. |
| `WaitingOfficeRecognition` | Ufficio: approvazione | `Closed` | Conclude il processo nel database dell'applicazione. |

### 4.2 Modifiche e rifiuti

| Stato iniziale | Evento | Stato risultante | Effetto sui dati |
| --- | --- | --- | --- |
| `InMobility` | Apertura di una modifica LA | `MobilityModificationPending` | Consente la preparazione della proposta. |
| `MobilityModificationPending` | Salvataggio esami e upload LA | Invariato | Conserva il piano `Approved` e salva la proposta `Pending`. |
| `MobilityModificationPending` | Docente approva | `InMobility` | Sostituisce gli esami approvati con quelli proposti, se presenti. |
| `MobilityModificationPending` | Docente rifiuta | `InMobility` | Elimina le proposte e mantiene il piano approvato. |
| `MobilityModificationPending` | Studente annulla la modifica | `InMobility` | Elimina gli esami proposti; non ripristina una copia storica di ogni altro campo. |
| `WaitingProf` o `WaitingOffice` | Rifiuto dell'attore competente | `Draft` | Permette la correzione della pratica. |
| `WaitingProfRecognition` o `WaitingOfficeRecognition` | Rifiuto dell'attore competente | `Returned` | Permette la revisione dei dati per il riconoscimento. |
| `Draft` | Eliminazione della bozza | Record eliminato | Rimuove dal DB pratica, esami e documenti associati. |



### 4.3 Esempio del piano proposto

Supponiamo che una pratica abbia due esami approvati, A e B. Lo studente propone A e C:

1. Il piano A–B rimane memorizzato con stato `Approved`.
2. La proposta A–C viene inserita in record distinti con stato `Pending`.
3. Se il docente approva, i vecchi record A–B vengono eliminati e quelli A–C diventano `Approved`.
4. Se il docente rifiuta, i record proposti A–C vengono eliminati e il piano A–B rimane valido.

Questo meccanismo protegge il piano vigente durante la decisione, senza realizzare un archivio permanente di tutte le versioni.

<a id="frontend"></a>

## 5. Collegamento con template e dati statici

### 5.1 Template per area funzionale

`render_template()` collega le funzioni Python alle pagine Jinja. I template presentano i dati, mentre query, transizioni e controlli applicativi sono nelle funzioni dei Blueprint.

| Area | File template |
| --- | --- |
| Struttura condivisa | `base.html` e `components/dashboard_footer.html`, `dashboard_navbar.html`, `global_confirm_modal.html`, `public_footer.html`, `public_navbar.html`. |
| Pagine pubbliche | `index.html`, `terms.html`, `privacy.html`, `faq.html`, `guidelines.html`, `office.html`. |
| Autenticazione e profilo | `register.html`, `login.html`, `verify_otp.html`, `forgot_password.html`, `reset_password.html`, `settings.html`. |
| Studente | `student_dashboard.html`, `new_mobility.html`, `student_edit_mobility.html`, `student_grades.html`, `student_history.html`, `student_sedi.html`. |
| Docente | `lecturer_dashboard.html`, `lecturer_history.html`. |
| Ufficio | `staff_dashboard.html`, `staff_archive.html`, `staff_statistics.html`, `staff_institutions.html`, `staff_lecturers.html`, `staff_students.html`. |
| Utility database | `db_admin.html`. |

Le classi CSS e gli script di interfaccia organizzano la presentazione, ma non sostituiscono le verifiche del backend. Nascondere un pulsante nel template non impedisce, da solo, di inviare una richiesta al relativo endpoint.

### 5.2 `app/static/data/departments.json`

**Responsabilità.** Fornisce un catalogo di dipartimenti sotto la chiave `departments`. Il template di registrazione lo recupera via `fetch()` per alimentare la scelta del dipartimento.

**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| Catalogo statico | Elenco distribuito come file, distinto dalle anagrafiche persistite in PostgreSQL. |
| JSON | Formato testuale che contiene la lista dei dipartimenti. |
| `fetch()` | API del browser usata per richiedere il file in modo asincrono. |

### 5.3 `app/static/data/exams_list.json`

**Responsabilità.** Contiene un catalogo sotto la chiave `exams`. Ogni elemento associa `study_course`, `local_code`, `local_title` e `local_credits`. È richiamato dai template di registrazione e di nuova mobilità per costruire le opzioni relative a corsi ed esami.

Il catalogo aiuta la compilazione dell'interfaccia. Nei modelli non c'è una tabella autonoma degli esami locali: `MappedExam` conserva i dati ricevuti per ogni abbinamento. La presenza del catalogo nel browser non equivale a una validazione server-side di ogni valore inviato.

**Glossario del file**

| Termine | Significato nel progetto |
| --- | --- |
| Catalogo degli esami | Raccolta dei codici, titoli e crediti disponibili nell'interfaccia. |
| Mapping | Abbinamento di un esame estero a un esame locale nella pratica. |
| Crediti | Quantità numerica associata all'attività formativa e conservata nel record. |
| Snapshot dei dati | Copia dei dati del corso/esame nel singolo abbinamento, distinta dal file catalogo. |

### 5.4 File caricati e risorse grafiche

| Percorso | Contenuto | Modulo che lo utilizza |
| --- | --- | --- |
| `app/static/uploads/la/` | File dei Learning Agreement. | `student.py` |
| `app/static/uploads/transcript/` | File dei Transcript. | `student.py` |
| `app/static/images/logo/` | Loghi delle istituzioni. | `overseas_staff.py`, seeder e template |
| `app/static/css/`, `app/static/js/` | Stili, interazioni, modali e globo. | Template pubblici e riservati |

Il database contiene riferimenti ai file, non i contenuti binari. Un backup completo deve quindi considerare separatamente dati relazionali e filesystem; la sola presenza di un record `Document` non prova che il relativo file esista.

<a id="precisazioni"></a>

## 6. Concetti trasversali e precisazioni tecniche

### 6.1 Transazioni: flush, commit e rollback

Le operazioni di inserimento o modifica vengono raccolte nella sessione SQLAlchemy. 
`flush()` le invia al database senza concludere la transazione;
`commit()` le conferma;
`rollback()` annulla quelle non confermate. La presenza di un `try/except` organizza la gestione degli errori, ma non è da sola la definizione delle proprietà ACID.



### 6.2 Autenticazione, ruolo e singola risorsa

I controlli rispondono a tre domande diverse:

| Livello | Domanda | Esempio nel progetto |
| --- | --- | --- |
| Autenticazione | L'utente ha effettuato l'accesso? | `login_required`. |
| Autorizzazione per ruolo | Può usare questa funzione? | Verifica di `current_user.role`. |
| Autorizzazione sulla risorsa | Può operare su questa specifica pratica? | Filtro sullo studente o sul docente referente. |

Il terzo livello non è implicito nei primi due. Questo spiega la differenza tra le query sulle pratiche dello studente e il recupero per solo ID nella valutazione del docente. Le rotte dell'utility amministrativa costituiscono un ulteriore caso distinto, perché non applicano i primi due controlli.

### 6.3 Matrice degli script di servizio

| File | Legge dati/schema | Inserisce o aggiorna | Elimina record | Elimina tabelle | Conferma interattiva |
| --- | --- | --- | --- | --- | --- |
| `test_db.py` | Sì | No | No | No | No |
| `seed_db.py` | Sì | Sì | No | No | No |
| `heavy_seed.py` | Sì | Sì | Sì, mediante ricreazione | Sì | No |
| `cleandb.py` | Sì, nell'esecuzione delle operazioni | No | Sì | No | Sì |
| `run.py` | Sì, per la creazione delle tabelle mancanti | Nessun dato demo | No | No | No |

Nessuno di questi script viene eseguito per redigere questa documentazione. La descrizione dei loro effetti deriva dalle istruzioni presenti nei file.

### 6.4 Distinzioni da mantenere nella relazione

| Concetto | Formulazione corretta |
| --- | --- |
| Modularità | I Blueprint dividono le responsabilità; non dimostrano da soli un'architettura a microservizi o un'adozione completa del Domain-Driven Design. |
| Hashing e cifratura | Le password sono verificate tramite hash; non vengono «decifrate» durante il login. |
| Sessione firmata | La firma protegge l'integrità del cookie, non la riservatezza del contenuto. |
| ENUM e workflow | Un ENUM limita i valori; le transizioni consentite richiedono ulteriori condizioni applicative. |
| Cascade e filesystem | Le cascate eliminano record; la rimozione fisica dei file richiede logica dedicata. |
| Soft delete e storico | Disattivare una sede mantiene i suoi record; lo shadowing degli esami non conserva ogni versione dopo l'approvazione. |
| Prestazioni | Le query aggregate riducono i dati da elaborare in Python; i tempi effettivi richiedono misurazioni. |
| Test e dati demo | Verificare la connessione o generare record non equivale a verificare tutti i flussi applicativi. |
| Diagnostica dello schema | Elencare le tabelle non dimostra che colonne, tipi e vincoli corrispondano interamente ai modelli. |

<a id="presentazione"></a>

## 7. Percorso di lettura per presentare il progetto

Una presentazione tecnica può seguire lo stesso ordine con cui il sistema viene costruito e utilizzato:

1. **Finalità e attori:** spiegare quale processo universitario viene gestito e le responsabilità dei tre ruoli.
2. **Configurazione e factory:** collegare `.env`, `config.py`, `create_app()` e registrazione dei Blueprint.
3. **Schema relazionale:** partire da `User` e dai profili, poi mostrare la centralità della pratica e le relazioni con documenti ed esami.
4. **Transazione concreta:** usare la registrazione o la creazione della pratica per spiegare `flush()`, chiavi esterne e `commit()`.
5. **Workflow:** seguire il percorso da `Draft` a `Closed`, distinguendo valutazione accademica e amministrativa.
6. **Modifiche in itinere:** illustrare il confronto fra esami `Approved` e `Pending` e la differenza fra rollback applicativo e rollback DB.
7. **Concorrenza e statistiche:** presentare il lock della valutazione d'ufficio e un'aggregazione per anno o stato.
8. **Strumenti di supporto:** distinguere diagnostica, seeding delle anagrafiche, dataset esteso e svuotamento.

Per ogni passaggio, il glossario del file corrispondente fornisce le definizioni collegate al codice. Le osservazioni sull'implementazione permettono di descrivere con precisione il lavoro presente, senza attribuirgli funzionalità soltanto previste nei commenti.
