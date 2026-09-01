/**
 * Funzione universale per richiamare un popup di conferma stile Glassmorphism.
 */
function openGlobalConfirm(actionUrl, title, text, confirmBtnText = 'Conferma', iconType = 'danger', iconClass = 'fa-solid fa-triangle-exclamation') {
    // 1. Popoliamo i testi
    document.getElementById('global-confirm-title').innerText = title;
    document.getElementById('global-confirm-text').innerText = text;
    
    // 2. Impostiamo il bottone
    const submitBtn = document.getElementById('global-confirm-submit-btn');
    submitBtn.innerHTML = confirmBtnText;
    
    // Se è 'danger', lo facciamo rosso, altrimenti usiamo i colori primari (blu)
    if(iconType === 'danger') {
        submitBtn.style.borderColor = '#ef4444';
        submitBtn.style.color = '#ef4444';
        submitBtn.style.background = 'rgba(239, 68, 68, 0.1)';
    } else {
        submitBtn.style.borderColor = 'var(--border-glass)';
        submitBtn.style.color = 'var(--text-light)';
        submitBtn.style.background = 'linear-gradient(135deg, rgba(var(--primary-rgb), 0.45), rgba(var(--primary-hover-rgb), 0.25))';
    }

    // 3. Gestiamo l'icona e il colore
    const iconDiv = document.getElementById('global-confirm-icon');
    iconDiv.className = `global-confirm-icon ${iconType}`;
    iconDiv.innerHTML = `<i class="${iconClass}"></i>`;

    // 4. Inseriamo la URL nel form
    document.getElementById('global-confirm-form').action = actionUrl;

    // 5. Apriamo il modale
    document.getElementById('global-confirm-modal').classList.add('active');
}

function closeGlobalConfirm() {
    document.getElementById('global-confirm-modal').classList.remove('active');
}