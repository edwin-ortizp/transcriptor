// Small action menus opened from a "⋯" button (docs/UI-DESIGN.md §6).
//   ui.menu(button, menu): menu is a [role=menu] element whose buttons are [role=menuitem],
//   [role=menuitemradio] or [role=menuitemcheckbox] (the caller keeps aria-checked up to date).
// Opens below the button, aligned right; ↑/↓, Inicio, Fin and Esc work; the focus returns to the button.
(function () {
  const ITEMS = '[role=menuitem], [role=menuitemradio], [role=menuitemcheckbox]';
  let openMenu = null;

  function items(menu) {
    return [...menu.querySelectorAll(ITEMS)].filter((item) => !item.disabled && !item.hidden);
  }

  function close(focusButton) {
    if (!openMenu) return;
    const { button, menu } = openMenu;
    openMenu = null;
    menu.hidden = true;
    button.setAttribute('aria-expanded', 'false');
    if (focusButton) button.focus();
  }

  function open(button, menu) {
    close(false);
    menu.hidden = false;
    button.setAttribute('aria-expanded', 'true');
    openMenu = { button, menu };
    const first = items(menu)[0];
    if (first) first.focus();
  }

  function attach(button, menu) {
    button.setAttribute('aria-haspopup', 'menu');
    button.setAttribute('aria-expanded', 'false');
    if (!menu.id) menu.id = 'menu-' + Math.random().toString(36).slice(2);
    button.setAttribute('aria-controls', menu.id);
    menu.querySelectorAll(ITEMS).forEach((item) => item.setAttribute('tabindex', '-1'));
    button.addEventListener('click', (event) => {
      event.stopPropagation();
      if (openMenu && openMenu.menu === menu) close(true); else open(button, menu);
    });
    // Item handlers run first (target phase); then the menu closes.
    menu.addEventListener('click', (event) => {
      if (event.target.closest(ITEMS)) close(true);
    });
    menu.addEventListener('keydown', (event) => {
      const list = items(menu), index = list.indexOf(document.activeElement);
      const move = { ArrowDown: index + 1, ArrowUp: index - 1, Home: 0, End: list.length - 1 }[event.key];
      if (move !== undefined && list.length) {
        event.preventDefault();
        list[(move + list.length) % list.length].focus();
      } else if (event.key === 'Escape') {
        event.preventDefault(); event.stopPropagation(); close(true);
      } else if (event.key === 'Tab') {
        close(false);
      }
    });
  }

  document.addEventListener('click', (event) => {
    if (openMenu && !openMenu.menu.contains(event.target)) close(false);
  });

  window.ui = window.ui || {};
  window.ui.menu = attach;
  window.ui.closeMenus = () => close(false);
})();
