'use strict';

(function () {
  const form = document.getElementById('loginBox');
  if (!form) return;

  const emailEl = document.getElementById('email');
  const pwEl = document.getElementById('password');
  const errEl = document.getElementById('loginError');
  const btn = document.getElementById('loginBtn');

  form.addEventListener('submit', (e) => {
    const email = emailEl.value.trim();
    const password = pwEl.value;

    emailEl.removeAttribute('aria-invalid');
    pwEl.removeAttribute('aria-invalid');

    if (!email || !password) {
      e.preventDefault();
      errEl.textContent = 'Enter your email address and password.';
      if (!email) {
        emailEl.setAttribute('aria-invalid', 'true');
        emailEl.focus();
      } else {
        pwEl.setAttribute('aria-invalid', 'true');
        pwEl.focus();
      }
      return;
    }

    btn.disabled = true;
    btn.textContent = 'Logging in…';
  });
})();
