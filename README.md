# OverseasHub — Gestione Mobilità Internazionale

Piattaforma web sviluppata in Python con Flask, SQLAlchemy e PostgreSQL per la gestione semplificata delle pratiche di mobilità Overseas (Ca' Foscari).

---

## 🚀 Quickstart (Avvio Rapido)

Se desideri testare subito il progetto in ambiente locale su Windows:

1. **Crea un database PostgreSQL vuoto** chiamato `overseashub` (o come preferisci nominalo nel tuo `.env`).
2. **Clona la repository** e posizionati nella cartella del progetto.
3. **Crea e attiva l'ambiente virtuale Python**:
   ```bash
   py -3 -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
4. **Installa le dipendenze**:
   ```bash
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
5. **Configura le variabili d'ambiente**:
   Copia il file di esempio e modificalo inserendo le tue credenziali PostgreSQL:
   ```bash
   Copy-Item .env.example .env
   ```
   *Esempio di `.env` per sviluppo locale:*
   ```env
   SECRET_KEY=una-chiave-segreta-casuale
   DB_USER=postgres
   DB_PASSWORD=tua-password-postgres
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=overseashub
   FLASK_DEBUG=True
   PORT=5000
   ```
6. **Inizializza il database e popola i dati di test**:
   Lo script `seed_db.py` creerà in automatico tutte le tabelle, i vincoli e gli account dimostrativi:
   ```bash
   python seed_db.py
   ```
7. **Avvia l'applicazione**:
   ```bash
   python run.py
   ```
   Apri il browser all'indirizzo: **`http://127.0.0.1:5000`**

---

## 👥 Credenziali Demo

Tutti gli account di test generati automaticamente da `seed_db.py` condividono la stessa password temporanea:
* **Password:** `Password123!`

| Ruolo | Email di Test | Note |
| :--- | :--- | :--- |
| **Studente 1** | `studente1@unive.it` | Pratica in attesa / bozza |
| **Studente 2** | `studente2@unive.it` | Pratica in attesa |
| **Studente 3** | `studente3@unive.it` | Pratica approvata |
| **Docente** | `docente@unive.it` | Gestione Learning Agreement e riconoscimento esami |
| **Staff Overseas** | `overseas@unive.it` | Verifiche amministrative e chiusura pratiche |

*Nota per docenti e staff:* Il sistema prevede una simulazione OTP per l'accesso protetto; in ambiente di sviluppo locale il codice di verifica viene stampato direttamente nel terminale.

---

## 📂 Struttura del Progetto

* **`app/`**: Application Factory, blueprint per ruolo (`auth`, `student`, `lecturer`, `overseas_staff`, `admin`), modelli ORM e template Jinja.
* **`config.py`**: Configurazione centralizzata e parsing sicuro delle variabili d'ambiente.
* **`run.py`**: Entry point principale per l'avvio del server di sviluppo Flask.
* **`seed_db.py`**: Script idempotente per la creazione automatica dello schema e l'inserimento delle anagrafiche demo.
* **`heavy_seed.py`**: Generatore di dataset esteso (utilizzato per test di carico e popolamento massivo delle dashboard).
* **`cleandb.py`**: Utility per lo svuotamento sicuro dei record con conferme interattive.
* **`requirements.txt`**: Elenco delle dipendenze Python con versioni esplicite.