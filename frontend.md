# OverseasHub — Documentazione tecnica del frontend

**Template HTML, fogli CSS, JavaScript e contratti con Flask**  
Revisione: 22 settembre 2026

Questo documento descrive il frontend presente in `app/templates`, `app/static/css` e `app/static/js`. La descrizione è stata ricavata dalla lettura del codice attuale e segue la stessa impostazione della documentazione del backend in [`backend.md`](backend.md): architettura, inventario dei file, responsabilità, flussi, collegamenti e un glossario vicino a ogni file.

Il frontend è server-rendered. Flask prepara il contesto, Jinja genera l'HTML e il browser applica CSS e JavaScript vanilla. Le interazioni sono quindi distribuite tra template, stili inline, quattro script condivisi e script locali incorporati in alcune pagine.

La documentazione non sostituisce un test end-to-end: descrive ciò che il codice statico implementa e segnala i punti che dipendono dal backend.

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
10. [Percorso di lettura](#lettura)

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

### Rendering e aggiornamento dello stato

Lo stato persistente arriva dal server. Il browser mantiene solo stato di presentazione o di bozza: tab attivo, modali, date selezionate, filtri, `sessionStorage` per la pratica studente corrente e `localStorage` per nascondere una pratica chiusa dalla dashboard. Un filtro o un accordion non modifica il database. Un form, invece, causa una richiesta HTTP e un nuovo rendering, salvo animazioni di conferma che precedono il normale submit.

### Dipendenze esterne caricate dal layout o dalle pagine

`base.html` carica Urbanist da Google Fonts e Font Awesome 6.5.2. Le pagine che usano componenti specifici caricano Flatpickr, Three.js, Globe.gl, Chart.js o jsPDF tramite CDN. Le versioni di Three.js, Globe.gl e Chart.js non sono fissate nel codice letto; Flatpickr è usato insieme alla locale italiana e jsPDF è fissato a 2.5.1 nella pagina analytics. La disponibilità e l'integrità di questi servizi sono quindi parte dell'ambiente di esecuzione.

<a id="struttura"></a>

## 2. Struttura e inventario

L'inventario effettivo contiene 47 file frontend: 10 CSS, 4 JavaScript e 33 template HTML. I due JSON in `app/static/data` sono documentati perché alimentano form e cataloghi, mentre `earth.jpg` è l'immagine usata dal globo.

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

`base.html` definisce i blocchi `styles`, `content` e `scripts`. Dopo il contenuto inserisce la modale di conferma globale e carica `main.js` e `modals.js`; il blocco `scripts` della pagina viene dopo questi script. Questo ordine permette alle pagine di sovrascrivere una funzione globale, come accade in `db_admin.html`, ma rende anche possibile una collisione tra modali con ID uguali.

Le pagine estendono il layout con `{% extends "base.html" %}`. La navbar e il footer vengono inclusi esplicitamente dalla pagina, non automaticamente dal layout: le pagine pubbliche usano i componenti pubblici, le aree autenticcate usano quelli dashboard e alcune pagine di wizard omettono intenzionalmente il footer.

### Convenzioni Jinja

Le liste e gli oggetti sono serializzati nel markup tramite interpolazione Jinja. `url_for` è il collegamento canonico agli endpoint; i form usano quasi sempre `method="POST"`. Alcune variabili sono inserite con `|safe`, in particolare il JSON del globo e le etichette HTML per il valore `NULL`. Questi punti richiedono che il contenuto fornito dal backend sia già validato o serializzato correttamente.

### Contratto dei selettori

Molto JavaScript cerca ID precisi: `globeViz`, `globeLoader`, `downloadPdfBtn`, `global-confirm-modal`, `global-confirm-form`, gli ID dei canvas analytics e gli ID dei pannelli tab. La rimozione o la rinomina di un ID rompe l'interazione senza produrre necessariamente un errore server. Le pagine usano inoltre classi comuni (`.glass-modal`, `.modal-content`, `.admin-table`, `.search-row`, `.btn-glass-nav`) definite in più fogli CSS.

### Flash message e modali

`modals.js` contiene l'engine per la modale di conferma e per l'alert globale, ma il payload atteso da `#flash-messages-payload` e gli elementi `#global-alert-modal` non sono presenti nel layout base corrente. Molte pagine mostrano invece i flash direttamente nel template. `global_confirm_modal.html` chiama `closeGlobalConfirm()`, mentre `modals.js` espone `closeModal(modalId)` e `openGlobalConfirm(...)`; alcune pagine definiscono una propria funzione di chiusura. È quindi importante trattare il sistema come una convenzione distribuita, non come un unico componente isolato.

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

Il foglio viene riutilizzato da registrazione, login, recupero password, reset, OTP, impostazioni e wizard studente. Le pseudo-classi `:focus-within`, `:has(...)` e `select:valid` modificano l'aspetto in base allo stato del browser; non sostituiscono la validazione server.

**Glossario del file:**

- **Dynamic field:** gruppo di campi mostrato in base al ruolo selezionato.
- **Validation feedback:** icona, bordo o testo che riflette la validazione client-side.
- **Flatpickr theme:** personalizzazione del calendario esterno per integrarlo nel tema scuro.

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

Definisce il contenitore e la superficie del globo, i marker delle sedi, il tooltip, gli effetti hover e il loader. La trasformazione geografica del marker esterno è gestita da Globe.gl; il foglio controlla il wrapper interno, il testo e il comportamento visuale. Sotto 768 px riduce il blur e nasconde i tooltip per lasciare spazio al touch.

Alcune regole marker compaiono in forma successiva per modificare scala e dimensioni tra desktop e mobile. La modalità `prefers-reduced-motion` elimina le transizioni locali; non disattiva da sola il renderer WebGL, che viene gestito da `globe.js`.

**Glossario del file:**

- **Marker wrapper:** elemento HTML interno applicato a una coordinata geografica.
- **Tooltip:** etichetta della sede mostrata vicino al marker.
- **Globe loader:** indicatore visuale mostrato prima della prima inquadratura.

### `app/static/css/faq.css`

Implementa pagina FAQ e ricerca locale. `.faq-item.active` apre la risposta, ruota l'icona e gestisce l'altezza visiva; il campo di ricerca e il messaggio vuoto completano il componente. I breakpoint riducono spaziature e dimensioni su 768 px.

La ricerca viene eseguita da uno script inline in `faq.html` usando testo della domanda e della risposta; il CSS fornisce solo la presentazione di visibile/nascosto e dell'empty state.

**Glossario del file:**

- **Accordion:** domanda richiudibile con una sola risposta visibile.
- **Empty state:** messaggio quando la ricerca non trova risultati.
- **Search surface:** campo e contenitore grafico della ricerca.

### `app/static/css/guidelines.css`

Presenta le linee guida in card numerate, badge, elenchi e griglia di download. I link sono predisposti per documenti futuri; lo script della pagina intercetta il click e mostra un messaggio “work in progress”. Il responsive a 768 px trasforma le griglie in flussi verticali.

**Glossario del file:**

- **Step card:** card che rappresenta una fase delle linee guida.
- **Download grid:** griglia dei documenti disponibili.
- **WIP state:** stato temporaneo per un link non ancora collegato a un file.

### `app/static/css/legal.css`

Concentra la tipografia di privacy e termini: wrapper, intestazione, data di aggiornamento, sezioni, paragrafi, liste e footer a larghezza piena. Il breakpoint mobile riduce margini e dimensione dei titoli. Non contiene un gestore del consenso né un editor legale: il testo è statico nel template.

**Glossario del file:**

- **Legal wrapper:** contenitore principale del documento legale.
- **Revision date:** data visualizzata come riferimento editoriale.
- **Legal section:** blocco semantico di una politica o di un termine.

### `app/static/css/office.css`

Disegna la pagina ufficio pubblico: griglia principale/sidebar, card degli orari, contatti, staff e pulsante di prenotazione. Il layout passa da due colonne a una sotto 900/768 px. Il form di prenotazione è in realtà un link `mailto`, quindi il foglio presenta un invito al contatto senza implementare un calendario.

**Glossario del file:**

- **Office grid:** griglia che divide informazioni principali e sidebar.
- **Contact card:** card con e-mail, telefono o referente.
- **Mailto booking:** collegamento che apre il client di posta con oggetto precompilato.

<a id="javascript"></a>

## 5. Documentazione JavaScript

### `app/static/js/main.js`

È lo script di navigazione globale. Al `DOMContentLoaded` collega hamburger, chiusura, pannello e overlay; `toggleMenu()` aggiunge o rimuove `.open`. Lo script implementa anche lo scroll spy: osserva le sezioni con `id`, confronta il link della navbar con `/#<id>`, aggiorna la classe attiva e sposta lo slider. Un listener `load` e uno `resize` ricalcolano posizione e larghezza dello slider.

Il codice verifica l'esistenza degli elementi prima di usarli, così può convivere con pagine senza navbar pubblica. Non implementa focus trap, chiusura con Escape o blocco del body; il click su un link non chiude necessariamente il pannello mobile.

**Glossario del file:**

- **Scroll spy:** sincronizzazione tra posizione di scroll e link attivo.
- **Nav slider:** elemento visuale spostato tramite `transform`.
- **Menu overlay:** superficie che intercetta la navigazione mobile.

### `app/static/js/modals.js`

Espone funzioni globali per modali e alert. `closeModal(id)` rimuove `.active`; `openGlobalConfirm(...)` riempie titolo, testo, icona e action del form `#global-confirm-form`; `openGlobalAlert(...)` imposta tema e contenuto dell'alert. In `DOMContentLoaded` cerca `#flash-messages-payload`, interpreta il JSON, prende l'ultimo messaggio e apre l'alert dopo 150 ms.

La funzione usa `innerText` per titolo e testo, ma `innerHTML` per icone e label configurabili. Il codice presuppone la presenza dei relativi ID: se il componente non è nel DOM, l'invocazione fallisce. Nel layout attuale non risultano il payload flash e il modal alert corrispondente; diverse pagine usano quindi flash HTML propri. Inoltre non definisce `closeGlobalConfirm()`, nome chiamato dal componente condiviso e implementato localmente solo in alcune pagine.

**Glossario del file:**

- **Global confirm:** modale POST per azioni distruttive o decisive.
- **Flash payload:** JSON server-rendered contenente categoria e messaggio Flask.
- **Modal contract:** insieme di ID che il markup deve fornire allo script.

### `app/static/js/home.js`

Gestisce il trascinamento del mosaico nella home con Pointer Events. Mantiene `startX`, `scrollLeft`, una soglia di cinque pixel e una richiesta `requestAnimationFrame` per limitare gli aggiornamenti. Supporta mouse e penna, cattura il puntatore quando possibile, pulisce su `pointerup`, `pointercancel`, perdita di cattura e `window.blur`, e sopprime il click successivo se l'azione era un drag.

Il touch rimane nativo grazie alla logica che non intercetta i puntatori touch come trascinamento custom; non esiste un carosello automatico. Lo script si avvia subito se il wrapper è disponibile oppure aspetta `DOMContentLoaded` una sola volta.

**Glossario del file:**

- **Pointer capture:** associazione temporanea del puntatore al wrapper durante il drag.
- **Drag threshold:** distanza minima che distingue click e trascinamento.
- **RAF queue:** aggiornamento differito e accorpato tramite `requestAnimationFrame`.

### `app/static/js/globe.js`

Inizializza il globo Globe.gl se esistono `#globeViz`, `window.Globe` e dati validi. Normalizza `lat`/`latitude` e `lng`/`lon`/`longitude`, scarta coordinate non numeriche o fuori intervallo e crea marker DOM con logo, testo e tooltip. Legge il colore primario dal CSS, riduce pixel ratio e interazioni su dispositivi compatti o con `saveData`, disattiva pan/zoom su touch quando possibile e limita l'autorotazione in modalità reduced motion.

Il globo usa materiale Three.js leggero, carica `earth.jpg` dopo il primo frame, configura poligoni da un GeoJSON remoto e osserva il resize del contenitore. Ferma l'autorotazione quando la pagina diventa hidden. Il commento parla di lazy loading, ma l'inizializzazione effettiva avviene al caricamento della pagina: non c'è `IntersectionObserver`. Il loader viene nascosto dopo il primo frame o dopo il fallback temporizzato; ciò segnala la prontezza visuale, non la conclusione di ogni richiesta di texture o GeoJSON.

**Glossario del file:**

- **Globe.gl:** libreria Three.js che rende il globo e le coordinate.
- **GeoJSON:** dataset remoto dei confini usato come poligoni.
- **Compact mode:** profilo ridotto per schermi piccoli, risparmio dati o hardware limitato.

<a id="componenti"></a>

## 6. Documentazione dei componenti HTML

### `app/templates/base.html`

È il layout Jinja comune. Imposta lingua italiana, charset, viewport, titolo, preload dello sfondo, preconnect ai font, Urbanist e Font Awesome. Carica `style.css`, il blocco `styles`, il blocco `content`, il componente `global_confirm_modal.html`, `main.js`, `modals.js` e infine il blocco `scripts` locale.

**Glossario:** `styles` è il blocco CSS aggiuntivo; `content` è il corpo della pagina; `scripts` è il punto di estensione JavaScript.

### `app/templates/components/public_navbar.html`

Navbar pubblica con anchor verso `/#home`, `#come-funziona`, `#esplora`, `#programma`, `#per-chi` e `#contatti`, più versione mobile con hamburger e chiusura. Usa `current_user` per mostrare login/registrazione oppure il dashboard del ruolo autenticato.

**Glossario:** `public navigation` è la navigazione marketing; `role routing` è la scelta del link dashboard in base al ruolo; `mobile panel` è il menu collassato.

### `app/templates/components/dashboard_navbar.html`

Navbar autenticata con nome utente, impostazioni, logout e link specifici per studente, docente, staff o amministratore. L'endpoint corrente determina la classe attiva; per lo staff raggruppa dashboard, archivio, statistiche e pagine anagrafiche. Il mobile panel usa gli stessi ID attesi da `main.js`.

**Glossario:** `endpoint active state` è l'evidenziazione della rotta corrente; `role menu` è l'insieme di link condizionale; `staff registry` identifica i link alle anagrafiche.

### `app/templates/components/public_footer.html`

Footer della parte pubblica con logo Ca' Foscari, navigazione, supporto, termini, privacy, contatto e copyright 2026. Il link admin alla vista DB è visivamente discreto ma resta presente nel markup.

**Glossario:** `support links` sono i collegamenti di assistenza; `legal links` sono privacy e terms; `admin shortcut` è il collegamento alla gestione DB.

### `app/templates/components/dashboard_footer.html`

Footer delle aree autenticate. Cambia link in base al ruolo, include risorse e anagrafiche staff e conserva alcuni placeholder `#` per funzioni future. Anche questo footer espone il collegamento amministrativo alla vista DB.

**Glossario:** `role-aware footer` è il footer condizionale; `resource placeholder` è un link ancora non collegato; `dashboard resource` è una risorsa interna dell'area.

### `app/templates/components/global_confirm_modal.html`

Markup condiviso per titolo, testo, icona, annullamento e form POST. Gli ID sono `global-confirm-modal`, `global-confirm-title`, `global-confirm-text`, `global-confirm-icon`, `global-confirm-form` e `global-confirm-submit-btn`. Il pulsante annulla chiama `closeGlobalConfirm()`; il componente non definisce `role="dialog"`, focus trap o un action iniziale.

**Glossario:** `confirm form` è il form che invia l'azione; `danger icon` è l'icona di conferma distruttiva; `modal action` è l'URL POST impostato a runtime.

<a id="pagine"></a>

## 7. Documentazione delle pagine HTML

### Pagine pubbliche

#### `app/templates/index.html`

È la landing page completa. Include navbar/footer pubblici, `home.css` ed `earth.css`; presenta hero, percorso in tre fasi, globo, ticker di istituzioni, statistiche, programma Overseas, mosaico “per chi” e contatti. Riceve `institutions` per nomi e loghi e `globe_data` per le coordinate. Un blocco JSON sicuro imposta `window.GLOBE_DATA`; in fondo vengono caricati Three.js, Globe.gl, `globe.js` e `home.js`.

Le statistiche “10+”, “100%” e “3” sono testo statico del marketing, non KPI ricavati in tempo reale. Il ticker duplica il contenuto, con la seconda copia `aria-hidden`, per ottenere una continuità visiva.

**Glossario:** `hero` è l'intestazione di apertura; `globe data` sono coordinate serializzate; `ticker` è il nastro scorrevole dei partner.

#### `app/templates/faq.html`

Presenta domande e risposte hardcoded con ricerca locale. Il listener click apre una sola `.faq-item` alla volta; il campo confronta domanda e risposta in minuscolo, chiude gli elementi non compatibili, nasconde le categorie durante la ricerca e mostra il messaggio vuoto. Non c'è chiamata al server per la ricerca.

**Glossario:** `FAQ item` è domanda più risposta; `category heading` raggruppa le domande; `local search` filtra il DOM già renderizzato.

#### `app/templates/guidelines.html`

Mostra le fasi operative, badge, elenchi e link per documenti. I link di download sono placeholder: lo script annulla il comportamento predefinito, mostra un alert WIP per circa 3,5 secondi e poi lo rimuove. Il template include `guidelines.css` e i componenti pubblici.

**Glossario:** `guideline step` è una fase descrittiva; `download placeholder` è un link senza file reale; `WIP alert` è l'avviso temporaneo.

#### `app/templates/office.html`

Pagina informativa dell'ufficio con orari, team, contatti e card di prenotazione. I contatti usano `mailto` e `tel`; la prenotazione prepara una e-mail con oggetto. Non è presente un calendario o un endpoint di prenotazione.

**Glossario:** `office hours` sono gli orari; `contact action` è mail/telefono; `booking link` apre il client di posta.

#### `app/templates/privacy.html` e `app/templates/terms.html`

Sono documenti legali statici. Estendono il layout, usano `legal.css`, includono testo, titoli e data editoriale e non contengono script di consenso, tracking o accettazione interattiva.

**Glossario:** `policy section` è una sezione normativa; `terms` sono condizioni d'uso; `privacy` descrive trattamento e diritti nel testo visualizzato.

### Autenticazione e account

#### `app/templates/register.html`

Form POST per nome, cognome, data di nascita, telefono, indirizzo, e-mail, password e ruolo. Mostra gruppi dinamici per studente (matricola/corso) o docente (dipartimento/ufficio), checkbox termini e calendario Flatpickr con età minima di 18 anni. Carica dipartimenti da `departments.json` e corsi da `exams_list.json`, costruendo un elenco univoco ordinato.

Lo script valida visivamente telefono, CAP, e-mail e complessità password; l'e-mail viene controllata con debounce tramite `auth.check_email`. Non c'è `AbortController`, quindi una risposta lenta può arrivare dopo una più recente. I campi non pertinenti vengono nascosti e perdono `required`, ma la decisione finale resta al backend.

**Glossario:** `dynamic role fields` sono i campi condizionali; `email debounce` ritarda il controllo remoto; `course catalog` è l'elenco dei corsi letto dal JSON.

#### `app/templates/login.html`

Form POST con e-mail, password, remember-me e link a recupero password e registrazione. Il toggle mostra/nasconde la password. I pulsanti Google, SPID e CIE sono mock: mostrano un alert informativo e non avviano un provider SSO.

**Glossario:** `remember me` chiede una sessione persistente; `mock SSO` è un'integrazione simulata; `flash message` è l'esito inviato dal server.

#### `app/templates/forgot_password.html`

Form minimale con e-mail verso `auth.forgot_password`, messaggi flash server e link di ritorno al login. Non effettua richieste AJAX né verifica la validità dell'indirizzo nel browser.

**Glossario:** `recovery request` è la richiesta di reset; `server flash` è il feedback dopo redirect; `reset link` porta alla rotta con token.

#### `app/templates/reset_password.html`

Riceve il token nella rotta e invia nuova password e conferma a `auth.reset_password`. Il toggle e la validazione visuale usano le convenzioni di `auth.css`; il token non viene creato né verificato dal JavaScript.

**Glossario:** `signed token` è il valore gestito dal backend; `password confirmation` confronta i due input; `reset form` è il POST finale.

#### `app/templates/verify_otp.html`

Visualizza sei caselle OTP. Gli input sono gestiti come gruppo: digitazione numerica passa al campo successivo, Backspace torna indietro, paste distribuisce i primi sei caratteri e un campo hidden `otp` raccoglie il valore. Al submit evidenzia i campi mancanti per un secondo; il server esegue la verifica reale e la scadenza.

**Glossario:** `OTP box` è una casella di una cifra; `hidden aggregate` è il campo concatenato; `paste distribution` distribuisce il codice nei sei input.

#### `app/templates/settings.html`

Form POST per dati personali e password opzionale. La vista iniziale mostra i valori correnti e una modalità visuale “read only”; il pulsante modifica abilita la form rimuovendo classi, mentre annulla esegue `form.reset()`. La data usa Flatpickr con massimo oggi. Il reset HTML non garantisce il ripristino dello stato interno del widget calendario.

**Glossario:** `view mode` è la modalità iniziale non editabile visivamente; `edit mode` abilita i controlli; `optional password` viene applicata solo se l'utente la compila.

### Area studente

#### `app/templates/new_mobility.html`

Wizard in quattro passaggi per destinazione, periodo/date, docente e mapping esami. Riceve istituzioni, docenti, disponibilità e corso; carica gli esami locali da `exams_list.json`; usa Flatpickr e disabilita intervalli già occupati. Le regole client impostano limiti diversi per First Semester, Second Semester e Full Year e verificano sovrapposizioni tra intervalli.

Il riepilogo viene costruito con `innerHTML` da dati di form; il form finale resta un POST normale. L'overlay di successo appare prima del submit differito, quindi rappresenta una conferma visuale e non l'esito già committato dal server. La pagina definisce anche una variante locale di `closeGlobalConfirm()`.

**Glossario:** `wizard step` è una schermata sequenziale; `availability map` è la mappa delle date/semestri occupati; `exam mapping` associa esame estero e locale.

#### `app/templates/student_edit_mobility.html`

Wizard ridotto per una pratica esistente. Precompila `pratica` e `display_exams`, conserva `application_id`, blocca visivamente i campi quando la pratica è in uno stato non modificabile e permette di aggiornare destinazione, periodo, date, docente ed esami quando consentito. Esclude la pratica corrente dai conflitti di calendario.

La schermata di riepilogo usa la stessa strategia `innerHTML` e il submit è ancora un POST. I campi nascosti e i blocchi locked sono un controllo di interfaccia: l'autorizzazione deve essere ripetuta dal backend.

**Glossario:** `locked mode` è il blocco visuale; `draft edit` è la modifica di una bozza; `current application exclusion` evita un falso conflitto con la pratica stessa.

#### `app/templates/student_dashboard.html`

Dashboard delle pratiche attive. Per ogni applicazione mostra fase, stato, studente, sede, documenti LA/transcript, esami, date e azioni coerenti con lo stato; include form per attivare, confermare date, iniziare o annullare modifica LA, caricare documenti, chiudere mobilità e inviare riconoscimento. Le modali di riepilogo e upload vengono spostate nel `body` prima dell'apertura.

Le tab per più pratiche usano `sessionStorage.activeStudentAppId`. `localStorage.hiddenStudentApps` nasconde una pratica chiusa solo dal browser, non la elimina. Le date mostrano limiti diversi dal wizard nuovo: First Semester arriva al 31 marzo, Second e Full Year al 30 ottobre. Il caricamento PDF mantiene il file selezionato e invia il form dopo un'animazione, senza upload AJAX.

**Glossario:** `active application` è la pratica mostrata; `document modal` è la modale di upload; `hidden application` è una preferenza locale di visualizzazione.

#### `app/templates/student_grades.html`

Form POST di valutazione per gli esami della pratica, con voti, lode e data. I nomi dei campi includono l'ID del mapping; il datepicker limita la data tra arrivo e rientro, con fallback a oggi. La lode viene mostrata se il voto è `30` o inizia con `A` e viene deselezionata quando il voto cambia.

Il submit verifica la form, mostra overlay di successo e usa il submit nativo dopo un ritardo. Come nelle altre pagine, l'animazione non è una risposta asincrona del server.

**Glossario:** `grade mapping` è il voto legato all'esame; `honors/lode` è l'attributo speciale; `exam date window` è l'intervallo arrivo-rientro.

#### `app/templates/student_history.html`

Elenca le pratiche storiche in card espandibili. Il dettaglio mostra note, esami e timeline di documenti/fasi costruita con Jinja, usando filtri per selezionare upload e rifiuti. L'ordine è derivato dalle date disponibili nei record, non da un audit log immutabile. Non ci sono ricerca AJAX o fetch al cambio di card.

**Glossario:** `history card` è una pratica archiviata; `expanded details` è il dettaglio aperto; `derived timeline` è una timeline ricostruita dai record.

#### `app/templates/student_sedi.html`

Mostra le istituzioni partner come card con ricerca client-side su nome, città e paese. Il contatore e lo stato delle sedi si aggiornano nascondendo le card non corrispondenti. Logo, sito e stato sono forniti dal server; la pagina non integra una mappa Globe.gl.

**Glossario:** `institution card` è la sede partner; `client filter` è la ricerca senza rete; `availability status` è lo stato visualizzato della sede.

### Area docente

#### `app/templates/lecturer_dashboard.html`

Raggruppa pratiche per studente e per fase di valutazione. Mostra documenti, esami precedenti/attuali e azioni di approvazione o rifiuto. I form puntano a `lecturer.evaluate`; il JavaScript apre una conferma o una modale di rifiuto, imposta action e hidden field e poi lascia al server il commit.

La ricerca filtra il testo delle card visibili; le tab cambiano fase. Le modali vengono spostate nel `body` e chiuse da backdrop/Escape. La selezione dei documenti è basata sugli elementi presenti nel markup, quindi non è un motore documentale indipendente.

**Glossario:** `phase tab` filtra la fase docente; `evaluation modal` raccoglie approvazione/rifiuto; `exam comparison` confronta mapping precedente e corrente.

#### `app/templates/lecturer_history.html`

Archivio docente con righe ricercabili e modali di dettaglio pre-renderizzate per ogni pratica. Il dettaglio comprende dati pratica, documenti, esami e timeline Jinja. La ricerca aggiorna contatore e riga “nessun risultato” senza nuove richieste HTTP; Escape chiude la modale attiva.

**Glossario:** `history row` è la riga filtrabile; `detail modal` è il dettaglio già nel DOM; `live counter` conta le righe visibili.

### Area staff

#### `app/templates/staff_dashboard.html`

Cruscotto operativo dello staff con pratiche da gestire, tab “tutte”, fase 1 e fase 3, card dossier, documenti e mapping esami. Le azioni di valutazione usano form POST verso `staff.evaluate`; il rifiuto richiede motivazione nella modale. La ricerca agisce sul testo delle card e viene reinizializzata quando cambia tab.

**Glossario:** `operational dossier` è la pratica in gestione; `phase 1/3` indicano i passaggi amministrativi; `reject reason` è la motivazione obbligatoria.

#### `app/templates/staff_archive.html`

Archivio globale delle pratiche con tabella, modali di dettaglio pre-renderizzate, timeline e filtri. All'apertura legge `q`, `search` o `filter` dalla query string e applica il filtro al testo già presente nel DOM. Non esegue paginazione o query live.

**Glossario:** `global archive` è l'insieme delle pratiche; `query filter` è il parametro URL; `pre-rendered detail` evita un fetch al click.

#### `app/templates/staff_statistics.html`

Pagina analytics con KPI totali, studenti attivi, sedi partner e docenti, cinque grafici e leaderboard delle istituzioni. Riceve `data` serializzato con `tojson`. Chart.js costruisce linea per anni, doughnut per stati, barre per periodi, corsi e dipartimenti; il leaderboard viene composto in `innerHTML`, con fallback ui-avatars per loghi mancanti.

Il pulsante PDF usa jsPDF 2.5.1: genera sfondo scuro, KPI, immagini dei canvas e righe leaderboard, quindi salva un file con data corrente. Le immagini remote possono dipendere da CORS; l'esportazione è interamente client-side e non crea un report lato server.

**Glossario:** `analytics payload` è l'oggetto `data`; `canvas chart` è il grafico renderizzato da Chart.js; `client PDF` è il documento creato dal browser.

#### `app/templates/staff_institutions.html`

Registro delle istituzioni con ricerca, ordinamento e modale di modifica. La form multipart gestisce nome, paese, città, URL, coordinate, stato e logo; i pulsanti collegano salvataggio, cancellazione e toggle di attivazione. L'ordinamento legge il testo delle celle e riorganizza le righe DOM.

Il client controlla lunghezze e formato numerico delle coordinate, ma non verifica l'intervallo geografico completo. L'eliminazione e il vincolo con pratiche esistenti devono essere garantiti dal backend.

**Glossario:** `institution registry` è l'anagrafica sedi; `multipart form` consente upload logo; `toggle active` cambia lo stato senza riscrivere la tabella dal server.

#### `app/templates/staff_lecturers.html`

Directory docenti in sola consultazione. Ricerca e ordinamento agiscono sulle righe; una modale mostra le pratiche del docente usando tabelle già presenti nel DOM e copia il contenuto nel pannello di dettaglio. Non c'è un form di modifica operativo, anche se il backend espone funzioni informative.

**Glossario:** `readonly directory` è l'elenco consultivo; `lecturer applications` è il dettaglio pratiche; `DOM copy` trasferisce markup già renderizzato nella modale.

#### `app/templates/staff_students.html`

Directory studenti in sola consultazione, con ricerca, ordinamento e modali di secondo livello per le pratiche. I dettagli di pratica, timeline ed esami sono pre-renderizzati e mostrati su richiesta; Escape chiude prima il dettaglio più interno. Non vengono caricati dati tramite AJAX e non c'è paginazione o virtualizzazione.

**Glossario:** `student directory` è l'anagrafica; `nested detail` è la modale pratica dentro il dettaglio studente; `pre-rendered data` è markup già generato dal server.

### Area amministrativa

#### `app/templates/db_admin.html`

È la vista DB con otto tab: Users, Students, Lecturers, Staff, Institutions, Applications, Documents e Mapped Exams. Ogni tab mostra colonne del modello, badge per valori null/booleani, logo o URL quando disponibili e azioni di cancellazione. I pulsanti di svuotamento chiamano `admin.clear_table`; le righe chiamano `admin.delete_record`.

La versione attuale usa attributi `data-*` e un event listener delegato per tab e conferme. Definisce una propria `openGlobalConfirm` e una propria modale con ID `global-db-confirm-modal`, così evita il componente generico ma sovrascrive il nome globale. Il form è sempre POST; la pagina non implementa modifica inline, paginazione o autorizzazione client-side.

**Glossario:** `admin tab` è una tabella logica; `clear table` svuota il dataset scelto; `delegated event` gestisce gli elementi dinamici dal document root.

<a id="dati"></a>

## 8. Dati statici e dipendenze esterne

### `app/static/data/departments.json`

Catalogo di dipartimenti usato dalla registrazione. Il JavaScript lo legge con `fetch`, crea option per il select e registra l'errore solo in console. Se il file non è raggiungibile, la pagina resta renderizzata ma il select può rimanere vuoto.

**Glossario:** `catalog JSON` è una fonte dati statica; `option population` costruisce le opzioni; `fetch failure` è l'errore non mostrato all'utente.

### `app/static/data/exams_list.json`

Catalogo degli esami locali e dei corsi di studio. Registrazione usa i corsi distinti; wizard studente filtra per `study_course` e popola codice, titolo e crediti. Il valore composto viene usato nel select e poi separato dal JavaScript.

**Glossario:** `local exam` è l'insegnamento dell'ateneo; `course filter` restringe gli esami al corso; `credit value` rappresenta i CFU/crediti.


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

Il wizard mantiene nel DOM destinazione, periodo, date, docente ed esami. Flatpickr e mappe di disponibilità riducono le combinazioni non valide; il riepilogo è visuale. Al submit il backend ricontrolla vincoli, crea o aggiorna la pratica e restituisce un redirect. Le date del wizard nuovo e quelle della dashboard attiva hanno finestre leggermente diverse: questo è un punto da mantenere allineato se le regole di periodo cambiano.

### Valutazione docente/staff

Le card filtrano localmente; la modale raccoglie approvazione o rifiuto e assegna l'URL al form. Il POST aggiorna stato e flash nel backend. Dopo il redirect il template ricostruisce le card.

### Upload documenti

Il browser usa form `multipart/form-data` con accettazione PDF e mostra un'animazione di successo prima del submit nativo. Il server deve validare estensione, MIME, dimensione, proprietario della pratica e destinazione del file. L'icona o il testo “success” nel frontend non attestano che il file sia stato salvato.

### Analytics e PDF

Staff riceve `data` dal backend, Chart.js costruisce i grafici nel canvas e jsPDF legge canvas e leaderboard per produrre un PDF locale. Il documento non viene memorizzato sul server e la qualità dipende dalla risoluzione dei canvas e dalla possibilità di leggere immagini remote.




<a id="lettura"></a>

## 10. Percorso di lettura

Per presentare il frontend in modo progressivo, il percorso più chiaro è:

1. `base.html` e i cinque componenti condivisi, per spiegare layout e convenzioni.
2. `style.css`, `dashboard.css` e `staff.css`, per illustrare il sistema visivo comune.
3. `main.js`, `modals.js`, `home.js` e `globe.js`, per le interazioni trasversali.
4. `index.html`, autenticazione e `student_dashboard.html`, per mostrare il ciclo pubblico-login-area privata.
5. `new_mobility.html`, `student_edit_mobility.html` e `student_grades.html`, per il flusso operativo dello studente.
6. Dashboard e storico docente/staff, quindi `staff_statistics.html` e `db_admin.html`.
7. `faq.html`, `guidelines.html`, `office.html`, `privacy.html` e `terms.html` come pagine informative autonome.

Il collegamento con rotte, modelli, ruoli, upload e vincoli di database è in [`backend.md`](backend.md). Letti insieme, i due documenti descrivono il percorso completo: richiesta HTTP, contesto Jinja, markup, interazione browser, endpoint Flask e persistenza.
