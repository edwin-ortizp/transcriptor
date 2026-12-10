// CHG-021: if the code on disk changed while the app runs (a git pull with the app open), say so:
// the running server still has the old code, so the pages may not work until the app is reopened.
(() => {
  const check = async () => {
    try {
      const info = await (await fetch('/info', {cache: 'no-store'})).json();
      const box = document.getElementById('updateNotice');
      if (box) box.hidden = !info.stale;
    } catch (_) { /* the server may be restarting */ }
  };
  addEventListener('focus', check);
  setInterval(check, 60000);
  check();
})();
