/* Dictation history and settings. Dictating itself happens with the global shortcut, not here. */
(() => {
  const dialog = $('dictationsDialog');
  let page = 0, items = [], total = 0, query = '', searchTimer, request = 0, hotkeyLabel = 'Ctrl+D', pendingHotkey = null;

  function friendlyDate(value) {
    const date = new Date(value); if (isNaN(date)) return '';
    const today = new Date(), yesterday = new Date(); yesterday.setDate(today.getDate() - 1);
    const time = date.toLocaleTimeString('es-CO', {hour:'2-digit', minute:'2-digit'});
    if (date.toDateString() === today.toDateString()) return `Hoy ${time}`;
    if (date.toDateString() === yesterday.toDateString()) return `Ayer ${time}`;
    return dateText(value);
  }
  const duration = seconds => { const n = Math.round(seconds || 0); return `${Math.floor(n / 60)}:${String(n % 60).padStart(2, '0')}`; };

  function card(item) {
    const article = document.createElement('article'); article.className = 'dictation-card';
    const meta = document.createElement('div'); meta.className = 'dictation-meta';
    const when = document.createElement('span'); when.textContent = `${friendlyDate(item.created_at)} · ${duration(item.duration)}`;
    const copy = document.createElement('button'); copy.type = 'button'; copy.textContent = 'Copiar';
    copy.setAttribute('aria-label', `Copiar dictado de ${friendlyDate(item.created_at)}`);
    copy.onclick = () => navigator.clipboard.writeText(item.text).then(() => notify('Dictado copiado')).catch(error);
    const remove = document.createElement('button'); remove.type = 'button'; remove.className = 'danger'; remove.textContent = 'Borrar';
    remove.setAttribute('aria-label', `Borrar dictado de ${friendlyDate(item.created_at)}`);
    remove.onclick = async () => {
      if (!confirm('¿Borrar este dictado? Irá a la papelera')) return;
      try { await api(`/dictations/${encodeURIComponent(item.id)}`, 'DELETE'); notify('Dictado enviado a la papelera'); await load(true); } catch (e) { error(e); }
    };
    meta.append(when, copy, remove);
    const text = document.createElement('p'); text.className = 'dictation-text'; text.textContent = item.text;
    article.append(meta, text);
    if (item.text.length > 220 || item.text.split('\n').length > 3) {
      const more = document.createElement('button'); more.type = 'button'; more.className = 'dictation-more'; more.textContent = 'Ver más';
      more.onclick = () => { const open = article.classList.toggle('expanded'); more.textContent = open ? 'Ver menos' : 'Ver más'; };
      article.append(more);
    }
    return article;
  }

  function render() {
    const list = $('dictationList'); list.replaceChildren(...items.map(card));
    if (!items.length) {
      $('dictationStatus').textContent = query ? `Ningún dictado contiene “${query}”` : `Aún no tienes dictados. Pulsa ${hotkeyLabel} en cualquier aplicación para empezar`;
    } else {
      $('dictationStatus').textContent = total === 1 ? '1 dictado' : `${total} dictados`;
    }
    $('dictationMore').hidden = items.length >= total;
  }

  async function load(reset = false) {
    if (reset) { page = 0; items = []; }
    const mine = ++request;
    const data = await api(`/dictations?q=${encodeURIComponent(query)}&page=${page}`);
    if (mine !== request) return;
    items = reset || page === 0 ? data.items : items.concat(data.items);
    total = data.total; render();
  }

  async function loadSettings() {
    const config = await api('/dictation-settings');
    hotkeyLabel = config.hotkey_label; pendingHotkey = null;
    $('dictationHotkey').value = config.hotkey_label;
    document.querySelectorAll('[name=dictationPaste]').forEach(radio => radio.checked = radio.value === config.paste);
    $('dictationSounds').checked = config.sounds; $('dictationLanguage').value = config.language;
    $('dictationEnabled').checked = config.enabled;
    $('dictationSettingsError').textContent = config.hotkey_error || (config.available ? '' : 'Los atajos globales solo funcionan en Windows.');
  }

  window.openDictations = async () => {
    if (privateView) return;
    player.pause(); if (!dialog.open) dialog.showModal();
    try { await Promise.all([loadSettings(), load(true)]); } catch (e) { $('dictationStatus').textContent = e.message; }
  };
  $('showDictations').onclick = () => window.openDictations();
  $('dictationSearch').oninput = () => { clearTimeout(searchTimer); searchTimer = setTimeout(() => { query = $('dictationSearch').value.trim(); load(true).catch(error); }, 250); };
  $('dictationMore').onclick = () => { page += 1; load().catch(error); };

  const KEY_NAMES = {' ':'space', Enter:'enter', Tab:'tab'};
  $('dictationHotkey').onkeydown = event => {
    if (['Control','Alt','Shift','Meta'].includes(event.key)) return;
    if (event.key === 'Tab' && !event.ctrlKey && !event.altKey && !event.metaKey) return; // keep keyboard navigation
    event.preventDefault();
    let key = KEY_NAMES[event.key] || (/^F\d{1,2}$/.test(event.key) ? event.key.toLowerCase() : null);
    if (!key && /^Key[A-Z]$/.test(event.code)) key = event.code.slice(3).toLowerCase();
    if (!key && /^Digit\d$/.test(event.code)) key = event.code.slice(5);
    const mods = [event.ctrlKey && 'ctrl', event.altKey && 'alt', event.shiftKey && 'shift', event.metaKey && 'win'].filter(Boolean);
    if (!key) { $('dictationSettingsError').textContent = 'Esa tecla no se puede usar en un atajo'; return; }
    if (!mods.length) { $('dictationSettingsError').textContent = 'El atajo debe incluir Ctrl, Alt, Shift o Win'; return; }
    pendingHotkey = [...mods, key].join('+');
    const label = k => ({ctrl:'Ctrl', alt:'Alt', shift:'Shift', win:'Win', space:'Espacio', enter:'Enter', tab:'Tab'}[k] || k.toUpperCase());
    $('dictationHotkey').value = pendingHotkey.split('+').map(label).join('+');
    $('dictationSettingsError').textContent = '';
  };

  $('dictationSettingsForm').onsubmit = async event => {
    event.preventDefault();
    const body = {paste: document.querySelector('[name=dictationPaste]:checked')?.value || 'cursor',
                  sounds: $('dictationSounds').checked, language: $('dictationLanguage').value, enabled: $('dictationEnabled').checked};
    if (pendingHotkey) body.hotkey = pendingHotkey;
    try { await api('/dictation-settings', 'POST', body); await loadSettings(); render(); notify('Ajustes de dictado guardados'); }
    catch (e) { $('dictationSettingsError').textContent = e.message; }
  };

  window.onDictation = data => {
    if (data.state === 'done' && dialog.open) load(true).catch(error);
  };
})();
