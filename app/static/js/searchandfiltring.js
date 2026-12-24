'use strict';

(function () {
  const form = document.getElementById('searchFilterForm');
  const sortSelect = document.getElementById('sortSelect');
  if (sortSelect && form) {
    sortSelect.addEventListener('change', () => form.submit());
  }
})();
