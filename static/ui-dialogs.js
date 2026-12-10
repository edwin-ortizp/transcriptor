// App dialogs that replace the native confirm()/prompt()/alert() (docs/UI-DESIGN.md §6).
//   await ui.confirm({title, message, confirmLabel, danger, barText}) → true | false
//   await ui.prompt({title, label, value, placeholder, maxLength, confirmLabel}) → text | null
//   await ui.choose({title, message, choices:[{value, label}]}) → value | null  (CHG-018: one button per option)
// One dialog at a time: later calls wait for the earlier ones. Esc cancels; a click outside does not.
// Windows shorter than 200 px (the discreet widget is 64 px) get a one-line bar instead of a dialog.
(function () {
  const COMPACT_HEIGHT = 200;
  let queue = Promise.resolve();
  let active = null;  // {finish(value)} of the open dialog or bar

  function element(tag, props, children) {
    const node = document.createElement(tag);
    Object.assign(node, props || {});
    (children || []).forEach((child) => child && node.append(child));
    return node;
  }

  function button(text, className) {
    return element('button', { type: 'button', textContent: text, className: className || '' });
  }

  function open(options, kind) {
    const run = () => new Promise((resolve) => {
      const opener = document.activeElement;
      // Each dialog settles once. Its late "close" event must not touch the next dialog,
      // which may already be open when that event fires (dialogs in a row).
      let settled = false;
      const done = (value) => {
        if (settled) return;
        settled = true;
        if (active && active.finish === done) active = null;
        teardown();
        if (opener && opener.isConnected && typeof opener.focus === 'function') opener.focus();
        resolve(value);
      };
      const cancelValue = kind === 'confirm' ? false : null;
      let teardown;
      if (kind === 'confirm' && window.innerHeight < COMPACT_HEIGHT) teardown = bar(options, done, cancelValue);
      else teardown = dialog(options, kind, done, cancelValue);
      active = { finish: done, cancelValue };
    });
    const next = queue.then(run, run);
    queue = next.catch(() => {});
    return next;
  }

  function dialog(options, kind, done, cancelValue) {
    const id = 'ui-dialog-' + Math.random().toString(36).slice(2);
    const title = element('h2', { id: id + '-title', className: 'ui-dialog-title', textContent: options.title || '' });
    const message = options.message ? element('p', { id: id + '-message', className: 'ui-dialog-message', textContent: options.message }) : null;
    const cancel = button(options.cancelLabel || 'Cancelar');
    const action = button(options.confirmLabel || (kind === 'prompt' ? 'Guardar' : 'Continuar'),
      options.danger ? 'danger' : 'primary');
    let input = null, counter = null;
    if (kind === 'prompt') {
      input = element('input', { type: 'text', className: 'ui-dialog-input', value: options.value || '', placeholder: options.placeholder || '' });
      input.setAttribute('aria-labelledby', id + '-title');
      if (options.label) input.setAttribute('aria-label', options.label);
      if (options.maxLength) counter = element('div', { className: 'ui-dialog-counter tabular' });
    }
    // ui.choose: the options are the actions; the first one is the suggested choice.
    const choices = kind === 'choose' ? (options.choices || []).map((choice, index) => {
      const node = button(choice.label, index === 0 ? 'primary' : '');
      node.onclick = () => done(choice.value);
      return node;
    }) : null;
    const box = element('dialog', { className: 'ui-dialog' + (choices ? ' ui-dialog-choose' : '') }, [
      title, message,
      input, counter,
      choices ? element('div', { className: 'ui-dialog-choices' }, choices) : null,
      element('div', { className: 'ui-dialog-footer' }, choices ? [cancel] : [cancel, action]),
    ]);
    box.setAttribute('aria-labelledby', title.id);
    if (message) box.setAttribute('aria-describedby', message.id);

    const valid = () => {
      if (!input) return true;
      const length = input.value.trim().length;
      if (counter) counter.textContent = input.value.length + '/' + options.maxLength;
      return length > 0 && (!options.maxLength || input.value.length <= options.maxLength);
    };
    const refresh = () => { action.disabled = !valid(); };
    const submit = () => { if (valid()) done(input ? input.value.trim() : true); };

    cancel.onclick = () => done(cancelValue);
    action.onclick = submit;
    if (input) {
      input.addEventListener('input', refresh);
      input.addEventListener('keydown', (event) => {
        if (event.key === 'Enter') { event.preventDefault(); submit(); }
      });
    }
    // Esc fires "cancel"; closing from outside (privacy mode) fires "close".
    box.addEventListener('cancel', (event) => { event.preventDefault(); done(cancelValue); });
    box.addEventListener('close', () => done(cancelValue));
    document.body.append(box);
    refresh();
    box.showModal();
    if (input) { input.focus(); input.select(); }
    else if (choices && choices.length) choices[0].focus();
    else (options.danger ? cancel : action).focus();
    return () => { if (box.open) box.close(); box.remove(); };
  }

  function bar(options, done, cancelValue) {
    const cancel = button(options.cancelLabel || 'Cancelar');
    const action = button(options.confirmLabel || 'Continuar', options.danger ? 'danger' : 'primary');
    const text = options.barText || options.message || options.title || '';
    const strip = element('div', { className: 'ui-bar', role: 'alertdialog' }, [
      element('span', { className: 'ui-bar-text', textContent: text, title: text }),
      element('div', { className: 'ui-bar-actions' }, [cancel, action]),
    ]);
    strip.setAttribute('aria-label', options.title || text);
    cancel.onclick = () => done(cancelValue);
    action.onclick = () => done(true);
    const onKey = (event) => { if (event.key === 'Escape') { event.preventDefault(); done(cancelValue); } };
    document.addEventListener('keydown', onKey, true);
    document.body.append(strip);
    (options.danger ? cancel : action).focus();
    return () => { document.removeEventListener('keydown', onKey, true); strip.remove(); };
  }

  window.ui = Object.assign(window.ui || {}, {
    confirm: (options) => open(options || {}, 'confirm'),
    prompt: (options) => open(options || {}, 'prompt'),
    choose: (options) => open(options || {}, 'choose'),
    // Cancels the open dialog, e.g. when content must be hidden.
    cancel: () => { if (active) active.finish(active.cancelValue); },
  });
})();
