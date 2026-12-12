'use strict';

const bookmarks = new Set();
const storageKey = 'awesome-grants:saved';
try {
  const items = JSON.parse(localStorage.getItem(storageKey) || '[]');
  if (Array.isArray(items)) items.forEach(url => bookmarks.add(url));
} catch { /* Browsing still works with storage disabled. */ }

function updateSavedCount() {
  document.querySelector('#saved-count').textContent = bookmarks.size ? String(bookmarks.size) : '';
}
updateSavedCount();

const menu = document.querySelector('#menu-toggle');
const nav = document.querySelector('#nav');
const groups = nav.querySelectorAll('details');
function toggleNav(open) {
  menu.setAttribute('aria-expanded', String(open));
  nav.classList.toggle('expanded', open);
}
menu.hidden = false;
menu.onclick = () => toggleNav(!nav.classList.contains('expanded'));
document.addEventListener('click', event => {
  groups.forEach(group => {
    if (!group.contains(event.target)) group.open = false;
  });
  if (!nav.contains(event.target) && !menu.contains(event.target)) toggleNav(false);
});
document.addEventListener('keydown', event => {
  if (event.key !== 'Escape') return;
  const group = nav.querySelector('details[open]');
  if (group) {
    group.open = false;
    group.querySelector('summary').focus();
  } else if (nav.classList.contains('expanded')) {
    toggleNav(false);
    menu.focus();
  }
});

// Keep dated calendar rows usable as the snapshot ages. The source remains printable.
const rows = document.querySelectorAll('.prose table tbody tr');
const utcDay = new Date().toISOString().slice(0, 10);
for (const row of rows) {
  const first = row.cells[0];
  if (/^\d{4}-\d{2}-\d{2}$/.test(first.textContent) && first.textContent < utcDay) {
    first.append(' (past)');
    row.classList.add('past');
  }
}
