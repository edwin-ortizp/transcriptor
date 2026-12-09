// Hash routes of the main window (docs/UX-DESIGN.md §2).
//   #/reuniones[/<id>[/<pestaña>]] · #/dictados[/<id>] · #/diccionario[/<vista>] · #/ajustes[/<grupo>]
// route.go(path) adds a history entry and fires "route-changed"; route.go(path, {replace:true})
// only rewrites the address (the caller already shows that state), so it never loops.
(function () {
  const SECTIONS = ['reuniones', 'dictados', 'diccionario', 'ajustes'];

  function parse(hash) {
    const parts = String(hash || '').replace(/^#\/?/, '').split('/').filter(Boolean).map((part) => {
      try { return decodeURIComponent(part); } catch (_) { return part; }
    });
    const known = !parts.length || SECTIONS.includes(parts[0]);
    const section = known && parts.length ? parts[0] : 'reuniones';
    if (section === 'reuniones' || section === 'dictados') return { section, id: known ? parts[1] || null : null, view: known ? parts[2] || null : null, known };
    return { section, id: null, view: parts[1] || null, known };
  }

  function format(section, ...rest) {
    return '#/' + [section, ...rest.filter(Boolean).map(encodeURIComponent)].join('/');
  }

  function go(path, options) {
    if (location.hash === path) return;
    if (options && options.replace) history.replaceState(null, '', path);
    else location.hash = path;
  }

  function current() { return parse(location.hash); }

  window.addEventListener('hashchange', () => {
    document.dispatchEvent(new CustomEvent('route-changed', { detail: current() }));
  });

  window.route = { SECTIONS, parse, format, go, current };
})();
