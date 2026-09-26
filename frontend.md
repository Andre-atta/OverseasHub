# OverseasHub — Documentazione tecnica del frontend

**Template HTML, fogli CSS, JavaScript e contratti con Flask**  
Revisione: 22 settembre 2026

Questo documento descrive il frontend presente in `app/templates`, `app/static/css` e `app/static/js`. La documentazione è stata ricavata dalla lettura del codice attuale e segue la stessa impostazione della documentazione del backend in [`backend.md`](backend.md): architettura, inventario dei file, responsabilità, flussi, collegamenti.

Il frontend è server-rendered. Flask prepara il contesto, Jinja genera l'HTML e il browser applica CSS e JavaScript vanilla. Le interazioni sono quindi distribuite tra template, stili inline, quattro script condivisi e script locali incorporati in alcune pagine.


## Indice

1. [Architettura e responsabilità](#architettura)
2. [Struttura e inventario](#struttura)
3. [Contratti comuni del frontend](#contratti)
4. [Documentazione CSS](#css)
5. [Documentazione JavaScript](#javascript)
6. [Documentazione dei componenti HTML](#componenti)
7. [Documentazione delle pagine HTML](#pagine)
8. [Dati statici e dipendenze esterne](#dati)
9. [Flussi principali](#flussi)


<a id="architettura"></a>

## 1. Architettura e responsabilità

Il browser riceve una pagina HTML completa a ogni navigazione o invio di form. I template condividono il layout di `base.html`; ogni area aggiunge il proprio foglio CSS, il markup e, quando serve, uno script inline. Le rotte Flask forniscono liste, oggetti e URL `url_for(...)`; il JavaScript gestisce lo stato transitorio dell'interfaccia, la validazione visuale e le richieste mirate come il controllo dell'e-mail.

```mermaid
flowchart TD
    Browser[Browser]
    Flask[Rotta Flask]
    Jinja[Jinja: template + contesto]
    Base[base.html]
    CSS[CSS condiviso e pagina]
    JS[JavaScript condiviso e inline]
    API[Endpoint e form POST]
    Data[Database / filesystem / JSON statici]

    Browser --> Flask
    Flask --> Data
    Flask --> Jinja
    Jinja --> Base
    Base --> CSS
    Base --> JS
    Base --> Browser
    Browser --> JS
    JS --> API
    API --> Flask
```

### Livelli applicativi

| Livello | Responsabilità | File principali |
| --- | --- | --- |
| Layout | Font, reset, navbar, footer, blocchi Jinja, script globali | `base.html`, `style.css`, componenti |
| Identità | Registrazione, login, OTP, recupero password, impostazioni | `auth.css`, pagine auth, script inline |
| Area studente | Creazione pratica, date, esami, documenti, voti e storico | `dashboard.css`, `new_mobility.html`, `student_dashboard.html` |
| Area docente | Valutazione pratica e storico delle pratiche | `lecturer_dashboard.html`, `dashboard.css` |
| Area staff | Verifica amministrativa, anagrafiche, archivio e analytics | `staff.css`, `staff_dashboard.html` |
| Amministrazione | Consultazione e cancellazione dei record | `db_admin.html` |
| Public site | Presentazione, sedi, FAQ, linee guida e contatti | `home.css`, `earth.css`, `faq.css`, `guidelines.css`, `office.css`, `legal.css` |


### Dipendenze esterne caricate dal layout o dalle pagine

`base.html` carica Urbanist da Google Fonts e Font Awesome 6.5.2. Le pagine che usano componenti specifici caricano Flatpickr, Three.js, Globe.gl, Chart.js o jsPDF tramite CDN. jsPDF è fissato a 2.5.1 nella pagina analytics. La disponibilità e l'integrità di questi servizi sono quindi parte dell'ambiente di esecuzione.

<a id="struttura"></a>

## 2. Struttura e inventario

L'inventario effettivo contiene 47 file frontend: 10 CSS, 4 JavaScript e 33 template HTML.

```text
app/
├── static/
│   ├── css/
│   │   ├── style.css
│   │   ├── auth.css
│   │   ├── dashboard.css
│   │   ├── staff.css
│   │   ├── home.css
│   │   ├── earth.css
│   │   ├── faq.css
│   │   ├── guidelines.css
│   │   ├── legal.css
│   │   └── office.css
│   ├── js/
│   │   ├── main.js
│   │   ├── modals.js
│   │   ├── home.js
│   │   └── globe.js
│   ├── data/
│   │   ├── departments.json
│   │   └── exams_list.json
│   └── images/general/earth.jpg
└── templates/
    ├── base.html
    ├── index.html, faq.html, guidelines.html, office.html
    ├── privacy.html, terms.html
    ├── login.html, register.html, forgot_password.html
    ├── reset_password.html, verify_otp.html, settings.html
    ├── student_dashboard.html, new_mobility.html
    ├── student_edit_mobility.html, student_grades.html
    ├── student_history.html, student_sedi.html
    ├── lecturer_dashboard.html, lecturer_history.html
    ├── staff_dashboard.html, staff_archive.html
    ├── staff_statistics.html, staff_institutions.html
    ├── staff_lecturers.html, staff_students.html
    ├── db_admin.html
    └── components/
        ├── public_navbar.html, public_footer.html
        ├── dashboard_navbar.html, dashboard_footer.html
        └── global_confirm_modal.html
```

Il nome dei file Python e gli endpoint collegati sono descritti in `backend.md`. Questo documento si concentra sul contratto dal punto di vista del browser: variabili Jinja consumate, ID DOM, form e funzioni JavaScript.

<a id="contratti"></a>

## 3. Contratti comuni del frontend

### Layout base

`base.html` definisce i blocchi `styles`, `content` e `scripts`. Dopo il contenuto inserisce la modale di conferma globale e carica `main.js` e `modals.js`; il blocco `scripts` della pagina viene dopo questi script. Questo ordine permette alle pagine di sovrascrivere una funzione globale.

Le pagine estendono il layout con `{% extends "base.html" %}`. La navbar e il footer vengono inclusi esplicitamente dalla pagina, non automaticamente dal layout: le pagine pubbliche usano i componenti pubblici, le aree autenticcate usano quelli dashboard e alcune pagine di wizard omettono intenzionalmente il footer.

### Convenzioni Jinja

Le liste e gli oggetti sono serializzati nel markup tramite interpolazione Jinja. `url_for` è il collegamento canonico agli endpoint; i form usano quasi sempre `method="POST"`. Alcune variabili sono inserite con `|safe`, in particolare il JSON del globo e le etichette HTML per il valore `NULL`. Questi punti richiedono che il contenuto fornito dal backend sia già validato o serializzato correttamente.

<a id="css"></a>

## 4. Documentazione CSS

I CSS sono fogli globali e non moduli isolati.

### `app/static/css/style.css`

È il foglio fondazionale. Esegue il reset (`box-sizing`, margini, padding), imposta il tema scuro, la famiglia Urbanist, la superficie principale e l'immagine di sfondo. Definisce navbar fissa, slider di navigazione, menu desktop/mobile, footer, pulsanti generici e le regole condivise per i contenitori pubblici. Il menu desktop viene nascosto sotto 1000 px; l'hamburger viene attivato sotto 900 px. La navbar usa livelli `z-index` separati per overlay e pannello.

Il foglio contiene anche la base visiva delle modali globali, ma non gestisce da solo la logica di apertura. Alcuni wrapper usano `transform: translateZ(0)` e `contain: content`; la home li sovrascrive dove serve per permettere lo scorrimento orizzontale e il globo.

**Glossario del file:**

- **Token tema:** variabili CSS per colori, font, sfondo e superfici.
- **Nav slider:** linea animata che segue il link attivo della navbar.
- **Breakpoint menu:** soglia responsive che sostituisce la navigazione desktop con il pannello mobile.

### `app/static/css/auth.css`

Raccoglie il design delle pagine di autenticazione e dei form complessi. Comprende card glassmorphism, campi con icone, focus, input password, checkbox, righe a due colonne, select, campi dinamici per ruolo, indicatori di validazione e alert flash. Include anche il tema Flatpickr usato per le date e regole per OTP, date di nascita e form stretti.

Il foglio viene riutilizzato da registrazione, login, recupero password, reset, OTP, impostazioni e wizard studente. Le pseudo-classi `:focus-within`, `:has(...)` e `select:valid` modificano l'aspetto in base allo stato del browser.

**Glossario del file:**

- **Dynamic field:** gruppo di campi mostrato in base al ruolo selezionato.
- **Validation feedback:** icona, bordo o testo che riflette la validazione client-side.
- **Flatpickr theme:** personalizzazione del calendario esterno per integrarlo nel tema.

### `app/static/css/dashboard.css`

È il foglio centrale delle aree operative. Definisce contenitori dashboard, griglie KPI, card, dossier, stepper delle fasi, tab accademiche, timeline, tabelle amministrative, badge di stato, modali, form wizard, calendari occupati, riconoscimento voti e overlay di successo. Sono presenti animazioni per ingresso, espansione dello storico e conferma.

Il suo perimetro è volutamente ampio: viene usato dalle pagine studente, docente, dashboard staff e amministrazione. Le regole per `.glass-modal`, `.modal-content`, `.btn-outline` e `.admin-table` possono essere rafforzate o sovrascritte da `staff.css` o dagli stili inline delle singole pagine.

**Glossario del file:**

- **Stepper:** indicatore sequenziale delle fasi di una pratica.
- **Dossier:** card che riunisce stato, studente, sede, documenti ed esami.
- **Timeline:** sequenza visuale delle date e delle decisioni di una pratica.

### `app/static/css/staff.css`

Estende la dashboard per l'ufficio Overseas. Aggiunge superfici solide, header analytics, tab segmentate, ricerca e ordinamento, badge e avatar, tabelle scrollabili, dropzone e form per loghi, griglie di grafici, leaderboard e link di registro. I breakpoint principali coprono desktop largo, tablet e mobile; alcune griglie passano da colonne multiple a una colonna.

Il foglio viene caricato dopo `dashboard.css` nelle pagine staff. La cascata dà quindi a `staff.css` precedenza pratica per token e componenti condivisi, anche se gli stili inline delle pagine possono ancora prevalere.

**Glossario del file:**

- **Segmented tab:** tab compatta per filtrare una vista operativa.
- **Dropzone:** area visiva per selezionare o sostituire un logo.
- **Leaderboard:** elenco ordinato delle istituzioni più selezionate.

### `app/static/css/home.css`

Gestisce la landing page: overlay scuro, hero, logo, sezione “come funziona”, passi, esplorazione del globo, ticker delle istituzioni, statistiche, programma orizzontale, mosaico degli obiettivi e contatti. Contiene animazioni e breakpoint per ridurre le colonne, disattivare alcuni blur e trasformare i pannelli in scorrimento orizzontale.

Il ticker usa un'animazione lunga, sospesa al passaggio del mouse; il mosaico può essere trascinato da `home.js`. Una regola `prefers-reduced-motion` riduce animazioni e transizioni. Il wrapper principale annulla alcune trasformazioni globali per non interferire con l'esperienza della home.

**Glossario del file:**

- **Ticker:** nastro continuo con i loghi delle istituzioni.
- **Mosaic drag:** trascinamento orizzontale del mosaico degli obiettivi.
- **Reduced motion:** modalità che riduce animazioni per preferenze di sistema.

### `app/static/css/earth.css`

Definisce il contenitore e la superficie del globo, i marker delle sedi, il tooltip, gli effetti hover e il loader. La trasformazione geografica del marker esterno è gestita da Globe.gl; il foglio controlla il wrapper interno, il testo e il comportamento visuale.


**Glossario del file:**

- **Marker wrapper:** elemento HTML interno applicato a una coordinata geografica.
- **Tooltip:** etichetta della sede mostrata vicino al marker.
- **Globe loader:** indicatore visuale mostrato prima della prima inquadratura.

### `app/static/css/faq.css`

Implementa pagina FAQ e ricerca locale. `.faq-item.active` apre la risposta, ruota l'icona e gestisce l'altezza visiva; il campo di ricerca e il messaggio vuoto completano il componente. I breakpoint riducono spaziature e dimensioni su 768 px.

La ricerca viene eseguita da uno script inline in `faq.html` usando testo della domanda e della risposta; il CSS fornisce solo la presentazione di visibile/nascosto e dell'empty state.

**Glossario del file:**

- **Empty state:** messaggio quando la ricerca non trova risultati.

### `app/static/css/guidelines.css`

Presenta le linee guida in card numerate, badge, elenchi e griglia di download. I link sono predisposti per documenti futuri; lo script della pagina intercetta il click e mostra un messaggio “work in progress”. 

**Glossario del file:**

- **Step card:** card che rappresenta una fase delle linee guida.
- **Download grid:** griglia dei documenti disponibili.
- **WIP state:** stato temporaneo per un link non ancora collegato a un file.

### `app/static/css/legal.css`

Concentra la tipografia di privacy e termini: wrapper, intestazione, data di aggiornamento, sezioni, paragrafi, liste e footer a larghezza piena. Il breakpoint mobile riduce margini e dimensione dei titoli. 

### `app/static/css/office.css`

Disegna la pagina ufficio pubblico: griglia principale/sidebar, card degli orari, contatti, staff e pulsante di prenotazione. Il layout passa da due colonne a una sotto 900/768 px. Il form di prenotazione è in realtà un link `mailto`, quindi il foglio presenta un invito al contatto.

**Glossario del file:**

- **Mailto booking:** collegamento che apre il client di posta con oggetto precompilato.

<a id="javascript"></a>

## 5. Documentazione JavaScript

### `app/static/js/main.js`

È lo script di navigazione globale. Al `DOMContentLoaded` collega hamburger, chiusura, pannello e overlay; `toggleMenu()` aggiunge o rimuove `.open`. Lo script implementa anche lo scroll spy: osserva le sezioni con `id`, confronta il link della navbar con `/#<id>`, aggiorna la classe attiva e sposta lo slider. Un listener `load` e uno `resize` ricalcolano posizione e larghezza dello slider.

**Glossario del file:**

- **Scroll spy:** sincronizzazione tra posizione di scroll e link attivo.


### `app/static/js/modals.js`

Espone funzioni globali per modali e alert. `closeModal(id)` rimuove `.active`; `openGlobalConfirm(...)` riempie titolo, testo, icona e action del form `#global-confirm-form`; `openGlobalAlert(...)` imposta tema e contenuto dell'alert. In `DOMContentLoaded` cerca `#flash-messages-payload`, interpreta il JSON, prende l'ultimo messaggio e apre l'alert dopo 150 ms.

La funzione usa `innerText` per titolo e testo, ma `innerHTML` per icone e label configurabili. Il codice presuppone la presenza dei relativi ID: se il componente non è nel DOM, l'invocazione fallisce. Nel layout attuale non risultano il payload flash e il modal alert corrispondente; diverse pagine usano quindi flash HTML propri. Inoltre non definisce `closeGlobalConfirm()`, nome chiamato dal componente condiviso e implementato localmente solo in alcune pagine.

**Glossario del file:**

- **Global confirm:** modale POST per azioni decisive.
- **Flash payload:** JSON server-rendered contenente categoria e messaggio Flask.

### `app/static/js/home.js`

Gestisce il trascinamento del mosaico nella home con Pointer Events. Mantiene `startX`, `scrollLeft`, una soglia di cinque pixel e una richiesta `requestAnimationFrame` per limitare gli aggiornamenti. 

### `app/static/js/globe.js`

Inizializza il globo Globe.gl se esistono `#globeViz`, `window.Globe` e dati validi. Normalizza `lat`/`latitude` e `lng`/`lon`/`longitude`, scarta coordinate non numeriche o fuori intervallo e crea marker DOM con logo, testo e tooltip. Legge il colore primario dal CSS, riduce pixel ratio e interazioni su dispositivi compatti o con `saveData`, disattiva pan/zoom su touch quando possibile e limita l'autorotazione in modalità reduced motion.

Il globo usa materiale Three.js leggero, carica `earth.jpg` dopo il primo frame, configura poligoni da un GeoJSON remoto e osserva il resize del contenitore. Ferma l'autorotazione quando la pagina diventa hidden.

**Glossario del file:**

- **Globe.gl:** libreria Three.js che rende il globo e le coordinate.

<a id="componenti"></a>

## 6. Documentazione dei componenti HTML

### `app/templates/base.html`

È il layout Jinja comune. Imposta lingua italiana, charset, viewport, titolo, preload dello sfondo, preconnect ai font, Urbanist e Font Awesome. Carica `style.css`, il blocco `styles`, il blocco `content`, il componente `global_confirm_modal.html`, `main.js`, `modals.js` e infine il blocco `scripts` locale.

**Glossario:** `styles` è il blocco CSS aggiuntivo; `content` è il corpo della pagina; `scripts` è il punto di estensione JavaScript.

### `app/templates/components/public_navbar.html`

Navbar pubblica con anchor verso `/#home`, `#come-funziona`, `#esplora`, `#programma`, `#per-chi` e `#contatti`, più versione mobile con hamburger e chiusura. Usa `current_user` per mostrare login/registrazione oppure il dashboard del ruolo autenticato.

### `app/templates/components/dashboard_navbar.html`

Navbar autenticata con nome utente, impostazioni, logout e link specifici per studente, docente, staff. L'endpoint corrente determina la classe attiva; per lo staff raggruppa dashboard, archivio, statistiche e pagine anagrafiche. Il mobile panel usa gli stessi ID attesi da `main.js`.

### `app/templates/components/public_footer.html`

Footer della parte pubblica con logo Ca' Foscari, navigazione, supporto, termini, privacy, contatto e copyright 2026. Il link admin alla vista DB è visivamente discreto ma resta presente nel markup.

### `app/templates/components/dashboard_footer.html`

Footer delle aree autenticate. Cambia link in base al ruolo, include risorse e anagrafiche staff e conserva alcuni placeholder `#` per funzioni future. Anche questo footer espone il collegamento amministrativo alla vista DB.

### `app/templates/components/global_confirm_modal.html`

Markup condiviso per titolo, testo, icona, annullamento e form POST. Gli ID sono `global-confirm-modal`, `global-confirm-title`, `global-confirm-text`, `global-confirm-icon`, `global-confirm-form` e `global-confirm-submit-btn`. Il pulsante annulla chiama `closeGlobalConfirm()`; il componente non definisce `role="dialog"`, focus trap o un action iniziale.


<a id="pagine"></a>

## 7. Documentazione delle pagine HTML

### Pagine pubbliche

#### `app/templates/index.html`

È la landing page completa. Include navbar/footer pubblici, `home.css` ed `earth.css`; presenta hero, percorso in tre fasi, globo, ticker di istituzioni, statistiche, programma Overseas, mosaico “per chi” e contatti. Riceve `institutions` per nomi e loghi e `globe_data` per le coordinate. Un blocco JSON sicuro imposta `window.GLOBE_DATA`; in fondo vengono caricati Three.js, Globe.gl, `globe.js` e `home.js`.

Le statistiche “10+”, “100%” e “3” sono testo statico del marketing, non KPI ricavati in tempo reale. Il ticker duplica il contenuto, con la seconda copia `aria-hidden`, per ottenere una continuità visiva.

**Glossario:** `hero` è l'intestazione di apertura; `globe data` sono coordinate serializzate; `ticker` è il nastro scorrevole dei partner.

#### `app/templates/faq.html`

Presenta domande e risposte hardcoded con ricerca locale. Il listener click apre una sola `.faq-item` alla volta; il campo confronta domanda e risposta, chiude gli elementi non compatibili, nasconde le categorie durante la ricerca e mostra il messaggio vuoto. Non c'è chiamata al server per la ricerca.

#### `app/templates/guidelines.html`

Mostra le fasi operative, badge, elenchi e link per documenti. I link di download sono placeholder: lo script annulla il comportamento predefinito, mostra un alert WIP per circa 3,5 secondi e poi lo rimuove. Il template include `guidelines.css` e i componenti pubblici.

#### `app/templates/office.html`

Pagina informativa dell'ufficio con orari, team, contatti e card di prenotazione. I contatti usano `mailto` e `tel`; la prenotazione prepara una e-mail con oggetto.

#### `app/templates/privacy.html` e `app/templates/terms.html`

Sono documenti legali statici. Estendono il layout, usano `legal.css`, includono testo, titoli e data editoriale e non contengono script di consenso, tracking o accettazione interattiva.

### Autenticazione e account

#### `app/templates/register.html`

Form POST per nome, cognome, data di nascita, telefono, indirizzo, e-mail, password e ruolo. Mostra gruppi dinamici per studente (matricola/corso) o docente (dipartimento/ufficio), checkbox termini e calendario Flatpickr con età minima di 18 anni. Carica dipartimenti da `departments.json` e corsi da `exams_list.json`, costruendo un elenco univoco ordinato.

Lo script valida visivamente telefono, CAP, e-mail e complessità password; l'e-mail viene controllata con debounce tramite `auth.check_email`.

#### `app/templates/login.html`

Form POST con e-mail, password, remember-me e link a recupero password e registrazione. Il toggle mostra/nasconde la password. I pulsanti Google, SPID e CIE sono mock: mostrano un alert informativo e non avviano un provider SSO.

#### `app/templates/forgot_password.html`

Form minimale con e-mail verso `auth.forgot_password`, messaggi flash server e link di ritorno al login.


#### `app/templates/reset_password.html`

Riceve il token nella rotta e invia nuova password e conferma a `auth.reset_password`. Il toggle e la validazione visuale usano le convenzioni di `auth.css`.


#### `app/templates/verify_otp.html`

Visualizza sei caselle OTP. Gli input sono gestiti come gruppo: digitazione numerica passa al campo successivo, Backspace torna indietro, paste distribuisce i primi sei caratteri e un campo hidden `otp` raccoglie il valore. Al submit evidenzia i campi mancanti per un secondo; il server esegue la verifica reale e la scadenza.


#### `app/templates/settings.html`

Form POST per dati personali e password. La vista iniziale mostra i valori correnti e una modalità visuale “read only”; il pulsante modifica abilita la form rimuovendo classi, mentre annulla esegue `form.reset()`.


### Area studente

#### `app/templates/new_mobility.html`

Wizard in quattro passaggi per destinazione, periodo/date, docente e mapping esami. Riceve istituzioni, docenti, disponibilità e corso; carica gli esami locali da `exams_list.json`; usa Flatpickr e disabilita intervalli già occupati. Le regole client impostano limiti diversi per First Semester, Second Semester e Full Year e verificano sovrapposizioni tra intervalli.

Il riepilogo viene costruito con `innerHTML` da dati di form; il form finale resta un POST normale. 

#### `app/templates/student_edit_mobility.html`

Wizard ridotto per una pratica esistente. Precompila `pratica` e `display_exams`, conserva `application_id`, blocca visivamente i campi quando la pratica è in uno stato non modificabile e permette di aggiornare destinazione, periodo, date, docente ed esami quando consentito. Esclude la pratica corrente dai conflitti di calendario.

La schermata di riepilogo usa la stessa strategia `innerHTML` e il submit è ancora un POST.

#### `app/templates/student_dashboard.html`

Dashboard delle pratiche attive. Per ogni applicazione mostra fase, stato, studente, sede, documenti LA/transcript, esami, date e azioni coerenti con lo stato; include form per attivare, confermare date, iniziare o annullare modifica LA, caricare documenti, chiudere mobilità e inviare riconoscimento. Le modali di riepilogo e upload vengono spostate nel `body` prima dell'apertura.

Le tab per più pratiche usano `sessionStorage.activeStudentAppId`. `localStorage.hiddenStudentApps` nasconde una pratica chiusa solo dal browser, non la elimina. Le date mostrano limiti diversi dal wizard nuovo: First Semester arriva al 31 marzo, Second e Full Year al 30 ottobre. 

#### `app/templates/student_grades.html`

Form POST di valutazione per gli esami della pratica, con voti, lode e data. I nomi dei campi includono l'ID del mapping; il datepicker limita la data tra arrivo e rientro, con fallback a oggi. La lode viene mostrata se il voto è `30` o inizia con `A` e viene deselezionata quando il voto cambia.

Il submit verifica la form, mostra overlay di successo e usa il submit nativo dopo un ritardo. Come nelle altre pagine, l'animazione non è una risposta asincrona del server.

#### `app/templates/student_history.html`

Elenca le pratiche storiche in card espandibili. Il dettaglio mostra note, esami e timeline di documenti/fasi costruita con Jinja, usando filtri per selezionare upload e rifiuti. L'ordine è derivato dalle date disponibili nei record. 

#### `app/templates/student_sedi.html`

Mostra le istituzioni partner come card con ricerca client-side su nome, città e paese. Il contatore e lo stato delle sedi si aggiornano nascondendo le card non corrispondenti. Logo, sito e stato sono forniti dal server.


### Area docente

#### `app/templates/lecturer_dashboard.html`

Raggruppa pratiche per studente e per fase di valutazione. Mostra documenti, esami precedenti/attuali e azioni di approvazione o rifiuto. I form puntano a `lecturer.evaluate`; il JavaScript apre una conferma o una modale di rifiuto, imposta action e hidden field e poi lascia al server il commit.

La ricerca filtra il testo delle card visibili; le tab cambiano fase. Le modali vengono spostate nel `body` e chiuse da backdrop/Escape.


#### `app/templates/lecturer_history.html`

Archivio docente con righe ricercabili e modali di dettaglio pre-renderizzate per ogni pratica. Il dettaglio comprende dati pratica, documenti, esami e timeline Jinja. La ricerca aggiorna contatore e riga “nessun risultato” senza nuove richieste HTTP; Escape chiude la modale attiva.

### Area staff

#### `app/templates/staff_dashboard.html`

Dashboard operativa dello staff con pratiche da gestire, tab “tutte”, fase 1 e fase 3, card dossier, documenti e mapping esami. Le azioni di valutazione usano form POST verso `staff.evaluate`; il rifiuto richiede motivazione nella modale. La ricerca agisce sul testo delle card e viene reinizializzata quando cambia tab.


#### `app/templates/staff_archive.html`

Archivio globale delle pratiche con tabella, modali di dettaglio pre-renderizzate, timeline e filtri. 

#### `app/templates/staff_statistics.html`

Pagina analytics con KPI totali, studenti attivi, sedi partner e docenti, cinque grafici e leaderboard delle istituzioni. Riceve `data` serializzato con `tojson`. Chart.js costruisce linea per anni, doughnut per stati, barre per periodi, corsi e dipartimenti; il leaderboard viene composto in `innerHTML`, con fallback ui-avatars per loghi mancanti.

Il pulsante PDF usa jsPDF: genera sfondo scuro, KPI, immagini dei canvas e righe leaderboard, quindi salva un file con data corrente. l'esportazione è interamente client-side e non crea un report lato server.

#### `app/templates/staff_institutions.html`

Registro delle istituzioni con ricerca, ordinamento e modale di modifica. La form multipart gestisce nome, paese, città, URL, coordinate, stato e logo; i pulsanti collegano salvataggio, cancellazione e toggle di attivazione. L'ordinamento legge il testo delle celle e riorganizza le righe DOM.

Il client controlla lunghezze e formato numerico delle coordinate, ma non verifica l'intervallo geografico completo. L'eliminazione e il vincolo con pratiche esistenti devono essere garantiti dal backend.

#### `app/templates/staff_lecturers.html`

Directory docenti in sola consultazione. Ricerca e ordinamento agiscono sulle righe; una modale mostra le pratiche del docente usando tabelle già presenti nel DOM e copia il contenuto nel pannello di dettaglio. 

#### `app/templates/staff_students.html`

Directory studenti in sola consultazione, con ricerca, ordinamento e modali di secondo livello per le pratiche. I dettagli di pratica, timeline ed esami sono pre-renderizzati e mostrati su richiesta; Escape chiude prima il dettaglio più interno. 

### Area amministrativa

#### `app/templates/db_admin.html`

È la vista DB con otto tab: Users, Students, Lecturers, Staff, Institutions, Applications, Documents e Mapped Exams. Ogni tab mostra colonne del modello, badge per valori null/booleani, logo o URL quando disponibili e azioni di cancellazione. I pulsanti di svuotamento chiamano `admin.clear_table`; le righe chiamano `admin.delete_record`.


<a id="dati"></a>

## 8. Dati statici e dipendenze esterne

### `app/static/data/departments.json`

Catalogo di dipartimenti usato dalla registrazione. Il JavaScript lo legge con `fetch`, crea option per il select e registra l'errore solo in console. Se il file non è raggiungibile, la pagina resta renderizzata ma il select può rimanere vuoto.

### `app/static/data/exams_list.json`

Catalogo degli esami locali e dei corsi di studio. Registrazione usa i corsi distinti; wizard studente filtra per `study_course` e popola codice, titolo e crediti.


<a id="flussi"></a>

## 9. Flussi principali

### Registrazione e autenticazione

```mermaid
sequenceDiagram
    participant U as Utente
    participant R as Template register/login
    participant JS as JavaScript
    participant F as Flask
    U->>R: Compila form
    R->>JS: Validazione visuale / cataloghi
    JS->>F: POST check-email (solo e-mail)
    F-->>JS: JSON disponibilità
    U->>F: POST registrazione o login
    F-->>U: Redirect + flash / dashboard
```

La validazione client migliora il feedback ma non è una barriera di sicurezza. Password, ruoli, disponibilità e sessione sono responsabilità del backend.

### Creazione o modifica pratica

Il wizard mantiene nel DOM destinazione, periodo, date, docente ed esami. Flatpickr e mappe di disponibilità riducono le combinazioni non valide; il riepilogo è visuale. Al submit il backend ricontrolla vincoli, crea o aggiorna la pratica e restituisce un redirect. 

### Upload documenti

Il browser usa form `multipart/form-data` con accettazione PDF e mostra un'animazione di successo prima del submit nativo. Il server deve validare estensione, MIME, dimensione, proprietario della pratica e destinazione del file. 

### Analytics e PDF

Staff riceve `data` dal backend, Chart.js costruisce i grafici nel canvas e jsPDF legge canvas e leaderboard per produrre un PDF locale. Il documento non viene memorizzato sul server e la qualità dipende dalla risoluzione dei canvas e dalla possibilità di leggere immagini remote.



