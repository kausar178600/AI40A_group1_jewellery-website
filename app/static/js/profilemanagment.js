'use strict';

(function () {
  const modal = document.getElementById('addressModal');
  const addressForm = document.getElementById('addressForm');
  const addBtn = document.getElementById('addAddressBtn');
  const closeBtn = document.getElementById('closeAddressModal');
  const titleEl = document.getElementById('addressFormTitle');

  function openAddModal() {
    if (!addressForm || !modal) return;
    addressForm.reset();
    addressForm.action = addressForm.dataset.addUrl;
    document.getElementById('addressId').value = '';
    titleEl.textContent = 'Add Delivery Address';
    modal.style.display = 'flex';
  }

  function closeModal() {
    if (modal) modal.style.display = 'none';
  }

  if (addBtn) addBtn.addEventListener('click', openAddModal);
  if (closeBtn) {
    closeBtn.addEventListener('click', closeModal);
    closeBtn.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') closeModal();
    });
  }

  window.addEventListener('click', (e) => {
    if (e.target === modal) closeModal();
  });

  document.querySelectorAll('.js-edit-address').forEach((btn) => {
    btn.addEventListener('click', () => {
      const id = btn.dataset.id;
      addressForm.action = '/addresses/' + encodeURIComponent(id) + '/edit';
      document.getElementById('addressId').value = id;
      document.getElementById('addressType').value = btn.dataset.type || '';
      document.getElementById('receiverName').value = btn.dataset.receiver || '';
      document.getElementById('addressPhone').value = btn.dataset.phone || '';
      document.getElementById('province').value = btn.dataset.province || '';
      document.getElementById('city').value = btn.dataset.city || '';
      document.getElementById('street').value = btn.dataset.street || '';
      document.getElementById('houseDetails').value = btn.dataset.details || '';
      document.getElementById('defaultAddress').checked = btn.dataset.default === '1';
      titleEl.textContent = 'Edit Delivery Address';
      modal.style.display = 'flex';
    });
  });

  document.querySelectorAll('.js-delete-address-form').forEach((form) => {
    form.addEventListener('submit', (e) => {
      if (!confirm('Are you sure you want to delete this delivery address?')) {
        e.preventDefault();
      }
    });
  });
})();
