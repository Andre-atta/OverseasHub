# OverseasHub

## Guida per l'avvio e la verifica

Questo documento descrive due procedure per avviare e testare OverseasHub:

1. avvio classico su Windows con Python, PostgreSQL e pgAdmin 4;
2. avvio containerizzato con Docker Compose.

La procedura Docker è il modo più rapido per una prima valutazione. La procedura classica è utile per verificare separatamente il database PostgreSQL, l'ambiente Python e il codice Flask.

**Viene consigliata la Procedura A.**

## 1. Contenuto del progetto

| File o cartella | Funzione |
| --- | --- |
| `app/` | Application Flask, modelli SQLAlchemy, blueprint, template, CSS e JavaScript. |
| `schema.sql` | Schema PostgreSQL con enum, tabelle, chiavi esterne e indici. |
| `seed_db.py` | Inserimento idempotente degli utenti demo, dei profili e delle istituzioni. |
| `heavy_seed.py` | Dataset esteso per statistiche e dashboard; usare solo in sviluppo. |
| `test_db.py` | Verifica della connessione e delle tabelle attese. |
| `run.py` | Avvio dell'application factory e del server Flask. |
| `config.py` | Lettura delle variabili d'ambiente e configurazione SQLAlchemy. |
| `Dockerfile` | Immagine dell'applicazione Flask. |
| `docker-compose.yml` | Servizi PostgreSQL e Flask collegati sulla stessa rete Docker. |
| `RELAZIONE_PROGETTO.md` | Relazione tecnica completa. |
| `docs/immagini/` | Schema ad oggetti e schema relazionale. |

## 2. Credenziali demo

`seed_db.py` crea account dimostrativi con la stessa password temporanea:

```text
Password: Password123!

Studenti:
  studente1@unive.it
  studente2@unive.it
  studente3@unive.it

Docenti:
  docente1@unive.it
  docente2@unive.it
  docente3@unive.it

Ufficio Overseas:
  overseas1@unive.it
  overseas2@unive.it
  overseas3@unive.it
```

Le credenziali sono esclusivamente dimostrative e non devono essere usate in produzione. Docenti e personale Overseas utilizzano anche l'OTP simulato: in ambiente locale il codice viene stampato nel terminale; con Docker si legge tramite `docker compose logs -f web`.

## 3. Procedura A - avvio classico

### Prerequisiti

Installare:

- Python 3.10 o superiore;
- PostgreSQL 14 o superiore;
- pgAdmin 4, oppure il client `psql`;
- Git, se il progetto viene scaricato da un repository.

### 3.1 Creazione del database

Aprire pgAdmin 4 e creare un database vuoto chiamato `overseashub_db` usando l'utente PostgreSQL locale.

In alternativa, da PowerShell:

```powershell
createdb -U postgres overseashub_db
```

Nel Query Tool di pgAdmin 4 aprire `schema.sql` ed eseguirlo sul database appena creato. Lo script crea i tipi enumerati, le otto tabelle, le chiavi esterne e i trigger. Deve essere eseguito su un database vuoto.

### 3.2 Configurazione Python

Aprire PowerShell nella cartella principale del progetto:

```powershell
cd D:\Projects\OverseasHub
py -3 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Aprire `.env` e impostare i valori della propria installazione PostgreSQL:

```dotenv
SECRET_KEY=una-chiave-locale-lunga-e-casuale
DB_USER=postgres
DB_PASSWORD=password-locale-postgres
DB_HOST=localhost
DB_PORT=5432
DB_NAME=overseashub_db
FLASK_DEBUG=False
PORT=5000
```


### 3.3 Dati dimostrativi e avvio

Con l'ambiente virtuale attivo:

```powershell
python seed_db.py
python run.py
```

Aprire nel browser:

```text
http://127.0.0.1:5000
```

`seed_db.py` è idempotente: può essere rieseguito per ripristinare gli account e le istituzioni di base senza creare pratiche di mobilità. `run.py` inizializza l'application factory e crea eventuali tabelle ORM mancanti.

### 3.4 Verifica del database

Aprire una seconda PowerShell nella stessa cartella, attivare l'ambiente e lanciare:

```powershell
.\venv\Scripts\Activate.ps1
python test_db.py
```

Il risultato atteso è:

```text
[✓] Database connection established successfully.
[✓] Schema verification passed!
```

Per una verifica funzionale completa, eseguire il flusso seguente nel browser:

1. accedere come studente;
2. creare una pratica e inserire un mapping di esami;
3. caricare il Learning Agreement;
4. accedere come docente e approvare la pratica;
5. accedere come Ufficio Overseas e approvare la partenza;
6. inserire date di arrivo e rientro e attivare la mobilità;
7. provare una modifica in itinere;
8. chiudere la mobilità, caricare il Transcript e inserire i voti;
9. completare il riconoscimento docente e la chiusura da parte dell'ufficio.

Per interrompere il server premere `Ctrl+C`; per uscire dall'ambiente virtuale eseguire `deactivate`.

## 4. Procedura B - avvio con Docker Compose

### Prerequisiti

Installare Docker Desktop e assicurarsi che sia in esecuzione. Non è necessario installare Python o PostgreSQL.

### 4.1 Avvio dei container

Aprire PowerShell nella cartella del progetto:

```powershell
cd D:\Projects\OverseasHub
docker compose up --build -d
```

La prima esecuzione:

1. scarica l'immagine PostgreSQL;
2. crea il database `overseashub_db`;
3. esegue automaticamente `schema.sql` sul volume PostgreSQL vuoto;
4. costruisce l'immagine Flask dal `Dockerfile`;
5. esegue `seed_db.py` nel container web;
6. avvia Flask sulla porta `5000`.

Controllare lo stato:

```powershell
docker compose ps
```

Il servizio `db` deve risultare `healthy` e il servizio `web` deve risultare attivo. Aprire quindi:

```text
http://127.0.0.1:5000
```

### 4.2 OTP e log dell'applicazione

Per vedere il codice OTP simulato o eventuali errori:

```powershell
docker compose logs -f web
```

Le credenziali demo sono quelle riportate nella sezione precedente. Il database è raggiunto dal container web con il nome host Docker `db`; non bisogna sostituirlo con `localhost` nella configurazione del servizio.

Se si vuole osservare il database Docker da pgAdmin 4, usare temporaneamente questi parametri locali definiti nel `docker-compose.yml`:

```text
Host: localhost
Port: 5432
Database: overseashub_db
User: postgres
Password: admin123
```

Queste credenziali appartengono soltanto alla configurazione dimostrativa Docker e devono essere cambiate per qualsiasi utilizzo diverso dalla valutazione locale.

### 4.3 Verifica del database nel container

Con i container attivi:

```powershell
docker compose exec web python test_db.py
```

Per controllare direttamente PostgreSQL:

```powershell
docker compose exec db pg_isready -U postgres -d overseashub_db
```

Per seguire i log di entrambi i servizi:

```powershell
docker compose logs -f
```

### 4.4 Arresto e ripristino

Per arrestare i servizi mantenendo il database Docker:

```powershell
docker compose down
```

Per ripartire da un database completamente vuoto, eliminando il volume PostgreSQL e rieseguendo `schema.sql` e `seed_db.py`:

```powershell
docker compose down -v
docker compose up --build -d
```

Il comando `down -v` elimina i dati presenti nel volume. Usarlo soltanto per una nuova dimostrazione o in ambiente di sviluppo.

## 5. Risoluzione dei problemi

### Porta 5000 occupata

Chiudere il processo che usa la porta oppure modificare la porta pubblicata nel file `docker-compose.yml`, mantenendo `PORT=5000` dentro il container. Per esempio:

```yaml
ports:
  - "5001:5000"
```

In questo caso l'applicazione sarà disponibile su `http://127.0.0.1:5001`.

### Database Docker già inizializzato

Gli script presenti in `/docker-entrypoint-initdb.d/` vengono eseguiti solo quando il volume PostgreSQL è vuoto. Se lo schema non viene aggiornato, eseguire:

```powershell
docker compose down -v
docker compose up --build -d
```

### Errore di connessione nella procedura classica

Controllare che PostgreSQL sia in esecuzione, che il database esista e che i valori in `.env` corrispondano a utente, password, porta e nome del database. Non usare `DB_HOST=db` nella procedura classica: quel nome funziona solo nella rete Docker Compose.

### Errore durante l'installazione Python

Verificare che l'ambiente virtuale sia attivo e che il comando usato sia `python -m pip`. Se PowerShell blocca l'attivazione dello script, eseguire una volta:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```
x
## 6. Riferimenti

- [Relazione tecnica](RELAZIONE_PROGETTO.md)
- [Documentazione backend](backend.md)
- [Documentazione frontend](frontend.md)
- [Schema PostgreSQL](schema.sql)
- [Schema ad oggetti](docs/immagini/schema-oggetti.jpeg)
- [Schema relazionale](docs/immagini/schema-relazionale.jpeg)
