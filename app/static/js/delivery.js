'use strict';

(function () {
  const pills = document.querySelectorAll('.js-delivery-filter');
  const cards = document.querySelectorAll('.js-delivery-card');
  if (!pills.length || !cards.length) return;

  pills.forEach((pill) => {
    pill.addEventListener('click', () => {
      const mode = pill.dataset.mode || 'all';
      pills.forEach((p) => p.classList.remove('active'));
      pill.classList.add('active');
      cards.forEach((card) => {
        card.style.display = mode === 'all' || card.dataset.mode === mode ? '' : 'none';
      });
    });
  });
})();
