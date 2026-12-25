'use strict';

(function () {
  const searchInput = document.getElementById('staffProductSearch');
  const rows = document.querySelectorAll('.js-staff-product-row');

  if (searchInput && rows.length) {
    searchInput.addEventListener('input', () => {
      const q = searchInput.value.trim().toLowerCase();
      rows.forEach((row) => {
        const hay = (row.dataset.search || row.textContent || '').toLowerCase();
        row.style.display = !q || hay.includes(q) ? '' : 'none';
      });
    });
  }

  document.querySelectorAll('.js-toggle-archive-form').forEach((form) => {
    form.addEventListener('submit', (ev) => {
      const btn = form.querySelector('button[type="submit"]');
      const label = btn ? btn.textContent.trim() : 'update';
      if (!window.confirm(`Confirm ${label.toLowerCase()} for this jewellery product?`)) {
        ev.preventDefault();
      }
    });
  });
})();
