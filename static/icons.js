// Line icons shared by every window (docs/UI-DESIGN.md §5).
// Drawn for this project: 24-unit box, 1.5 stroke, currentColor. No emoji or glyphs as icons.
(function () {
  const paths = {
    sessions: '<path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r=".9" fill="currentColor"/><circle cx="4.5" cy="12" r=".9" fill="currentColor"/><circle cx="4.5" cy="18" r=".9" fill="currentColor"/>',
    privacy: '<path d="M2.5 12s3.5-6.5 9.5-6.5 9.5 6.5 9.5 6.5-3.5 6.5-9.5 6.5S2.5 12 2.5 12z"/><circle cx="12" cy="12" r="2.8"/>',
    pin: '<path d="M9 3.5h6M10 3.5v6.5l-3.5 4h11l-3.5-4V3.5M12 14v6.5"/>',
    settings: '<path d="M4 7h9M18 7h2M4 17h3M12 17h8"/><circle cx="15.5" cy="7" r="2.2"/><circle cx="9.5" cy="17" r="2.2"/>',
    minimize: '<path d="M6 12h12"/>',
    close: '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
    mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21"/>',
    speaker: '<path d="M4 9.5h3.5L12 6v12l-4.5-3.5H4z"/><path d="M15.5 9.5a3.5 3.5 0 0 1 0 5M18 7a7 7 0 0 1 0 10"/>',
    'chevron-down': '<path d="M7 10l5 5 5-5"/>',
    flag: '<path d="M6 21V4M6 4.5h11l-2.5 4 2.5 4H6"/>',
    backup: '<path d="M5 4h11l3 3v13H5z"/><path d="M8.5 4v4.5h6V4M8.5 20v-5.5h7V20"/>',
    play: '<path d="M8 5.5v13l10-6.5z"/>',
    pause: '<rect x="6.5" y="5" width="3.5" height="14" rx="1" fill="currentColor" stroke="none"/><rect x="14" y="5" width="3.5" height="14" rx="1" fill="currentColor" stroke="none"/>',
    refresh: '<path d="M19.5 12a7.5 7.5 0 1 1-2.2-5.3M19.5 4.5v4h-4"/>',
    grip: '<g fill="currentColor" stroke="none"><circle cx="9" cy="6" r="1.3"/><circle cx="15" cy="6" r="1.3"/><circle cx="9" cy="12" r="1.3"/><circle cx="15" cy="12" r="1.3"/><circle cx="9" cy="18" r="1.3"/><circle cx="15" cy="18" r="1.3"/></g>',
    record: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3.2" fill="currentColor"/>',
    waveform: '<path d="M3.5 12h1.5M7.5 8.5v7M11 5v14M14.5 8v8M18 10.5v3M20.5 12h0"/>',
    check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    meetings: '<circle cx="9" cy="8.5" r="3"/><path d="M3.5 19a5.5 5.5 0 0 1 11 0"/><circle cx="16.5" cy="9.5" r="2.5"/><path d="M15.5 14.2a4.5 4.5 0 0 1 5 4.8"/>',
    dictation: '<rect x="8" y="3" width="5.5" height="10" rx="2.75"/><path d="M5 10.5a5.75 5.75 0 0 0 11.5 0M10.75 16.25V20.5"/><path d="M18.5 7.5a4 4 0 0 1 0 5M20.5 5.5a7 7 0 0 1 0 9"/>',
    dictionary: '<path d="M3.5 18l4-11 4 11M5 14h5"/><path d="M20 18v-4.2a2.6 2.6 0 0 0-4.7-1.5M20 15.5c-.4-.3-1.3-.6-2.4-.6-1.7 0-2.6.8-2.6 1.6 0 .9.8 1.6 2.1 1.6 1.4 0 2.9-.9 2.9-2.6"/>',
    widget: '<rect x="3.5" y="4.5" width="17" height="15" rx="2"/><path d="M3.5 9h17M7 6.8h.01M9.5 6.8h.01"/><rect x="11.5" y="12" width="6" height="4.5" rx="1"/>',
    more: '<g fill="currentColor" stroke="none"><circle cx="6" cy="12" r="1.5"/><circle cx="12" cy="12" r="1.5"/><circle cx="18" cy="12" r="1.5"/></g>',
  };

  function svg(name) {
    const body = paths[name];
    if (!body) throw new Error('Icono desconocido: ' + name);
    return '<svg class="icon icon-' + name + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" ' +
      'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' + body + '</svg>';
  }

  function node(name) {
    const holder = document.createElement('span');
    holder.innerHTML = svg(name);
    return holder.firstChild;
  }

  // Replaces the content of every [data-icon] element with its SVG.
  function hydrate(root) {
    (root || document).querySelectorAll('[data-icon]').forEach((element) => {
      element.innerHTML = svg(element.dataset.icon);
    });
  }

  window.Icons = { names: Object.keys(paths), svg, node, hydrate };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => hydrate());
  else hydrate();
})();
