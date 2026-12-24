'use strict';

(function () {
  const modal = document.getElementById('staffModal');
  const form = document.getElementById('staffForm');
  const openBtn = document.getElementById('openStaffModalBtn');
  const closeBtn = document.getElementById('closeStaffModal');
  const titleEl = document.getElementById('formTitle');

  if (openBtn && modal && form) {
    openBtn.addEventListener('click', () => {
      form.reset();
      document.getElementById('staffId').value = '';
      titleEl.textContent = 'Add New Staff';
      modal.style.display = 'flex';
    });
  }

  if (closeBtn && modal) {
    closeBtn.addEventListener('click', () => { modal.style.display = 'none'; });
  }

  window.addEventListener('click', (e) => {
    if (e.target === modal) modal.style.display = 'none';
  });

  document.querySelectorAll('.js-edit-staff').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.getElementById('staffId').value = btn.dataset.id || '';
      document.getElementById('staffName').value = btn.dataset.name || '';
      document.getElementById('staffEmail').value = btn.dataset.email || '';
      document.getElementById('staffPhone').value = btn.dataset.phone || '9800000000';
      document.getElementById('staffRole').value = btn.dataset.role || '';
      document.getElementById('staffStatus').value = btn.dataset.status || 'Active';
      document.getElementById('staffPassword').value = '';
      titleEl.textContent = 'Update Staff Account';
      modal.style.display = 'flex';
    });
  });
})();
