'use strict';

(function () {
  const form = document.getElementById('browseFilterForm');
  const priceRange = document.getElementById('priceRange');
  const priceValue = document.getElementById('priceValue');

  if (priceRange && priceValue) {
    priceRange.addEventListener('input', () => {
      const val = Number(priceRange.value);
      priceValue.textContent = 'Up to NPR ' + val.toLocaleString('en-IN');
    });
    priceRange.addEventListener('change', () => {
      if (form) form.submit();
    });
  }

  ['categorySelect', 'collectionSelect', 'materialSelect', 'availabilitySelect'].forEach((id) => {
    const el = document.getElementById(id);
    if (el && form) {
      el.addEventListener('change', () => form.submit());
    }
  });
})();
