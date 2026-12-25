'use strict';

(function () {
  const buttons = document.querySelectorAll('.js-purity-filter');
  const rows = document.querySelectorAll('.js-purity-row');
  if (!buttons.length || !rows.length) return;

  buttons.forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = (btn.dataset.metal || 'all').toLowerCase();
      buttons.forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');

      rows.forEach((row) => {
        const metal = (row.dataset.metal || '').toLowerCase();
        row.style.display = target === 'all' || metal === target ? '' : 'none';
      });
    });
  });
})();
