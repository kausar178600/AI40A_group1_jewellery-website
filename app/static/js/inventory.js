'use strict';

(function () {
  const pills = document.querySelectorAll('.js-inv-filter');
  const searchInput = document.getElementById('invSearchInput');
  const rows = document.querySelectorAll('.js-inv-row');
  if (!rows.length) return;

  let activeFlag = 'all';

  const applyFilter = () => {
    const q = searchInput ? searchInput.value.trim().toLowerCase() : '';
    rows.forEach((row) => {
      const flag = row.dataset.flag || 'ok';
      const hay = (row.dataset.search || row.textContent || '').toLowerCase();
      const flagMatch = activeFlag === 'all' || flag === activeFlag;
      const textMatch = !q || hay.includes(q);
      row.style.display = flagMatch && textMatch ? '' : 'none';
    });
  };

  pills.forEach((pill) => {
    pill.addEventListener('click', () => {
      activeFlag = pill.dataset.flag || 'all';
      pills.forEach((p) => p.classList.remove('active'));
      pill.classList.add('active');
      applyFilter();
    });
  });

  if (searchInput) {
    searchInput.addEventListener('input', applyFilter);
  }
})();
