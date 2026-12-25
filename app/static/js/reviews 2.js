'use strict';

(function () {
  document.querySelectorAll('.js-review-rating').forEach((sel) => {
    const badge = sel.parentElement && sel.parentElement.querySelector('.js-star-preview');
    const syncStars = () => {
      if (!badge) return;
      const val = parseInt(sel.value || '5', 10);
      badge.textContent = '★'.repeat(val) + '☆'.repeat(5 - val);
    };
    sel.addEventListener('change', syncStars);
    syncStars();
  });
})();
