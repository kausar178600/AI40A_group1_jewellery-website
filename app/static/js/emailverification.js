'use strict';

(function () {
  const forms = document.querySelectorAll('form[action*="resend-verification"]');
  forms.forEach((form) => {
    form.addEventListener('submit', () => {
      const btn = form.querySelector('button[type="submit"]');
      if (btn) {
        btn.disabled = true;
        btn.textContent = 'Sending link…';
      }
    });
  });
})();
