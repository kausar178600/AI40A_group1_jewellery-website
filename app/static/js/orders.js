'use strict';

(function () {
  const searchInput = document.getElementById('orderSearchInput');
  const rows = document.querySelectorAll('.js-order-row');

  if (searchInput && rows.length) {
    searchInput.addEventListener('input', () => {
      const q = searchInput.value.trim().toLowerCase();
      rows.forEach((row) => {
        const hay = (row.dataset.search || row.textContent || '').toLowerCase();
        row.style.display = !q || hay.includes(q) ? '' : 'none';
      });
    });
  }

  const printBtn = document.getElementById('printOrderBtn');
  if (printBtn) {
    printBtn.addEventListener('click', () => window.print());
  }
})();
