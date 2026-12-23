'use strict';

(function () {
  const $ = (id) => document.getElementById(id);
  const form = $('regForm');
  if (!form) return;

  const fields = ['name', 'email', 'phone', 'password'];
  const touched = new Set();
  const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
  const cleanPhone = (v) => v.replace(/[\s\-()]/g, '');

  const rules = {
    name(v) {
      if (!v) return 'Enter your full name.';
      if (v.length < 2) return 'Your name must be at least 2 characters.';
      if (!/^[A-Za-z][A-Za-z\s.'-]*$/.test(v)) return 'Use letters, spaces, periods, hyphens or apostrophes only.';
      return '';
    },
    email(v) {
      if (!v) return 'Enter your email address.';
      if (!EMAIL_RE.test(v)) return 'Enter a valid email address, like name@example.com.';
      return '';
    },
    phone(v) {
      if (!v) return 'Enter your phone number.';
      if (!/^\+?\d{7,15}$/.test(cleanPhone(v))) return 'Enter a valid phone number with 7 to 15 digits.';
      return '';
    },
    password(v) {
      if (!v) return 'Create a password.';
      if (v.length < 8) return 'Your password must be at least 8 characters.';
      if (!/[A-Z]/.test(v) || !/[a-z]/.test(v) || !/\d/.test(v) || !/[^A-Za-z0-9]/.test(v)) {
        return 'Include uppercase, lowercase, a number, and a special symbol.';
      }
      return '';
    }
  };

  const read = (k) => (k === 'password' ? $(k).value : $(k).value.trim());

  function show(k, msg) {
    $('e-' + k).textContent = msg;
    const box = $('f-' + k);
    box.classList.toggle('invalid', !!msg);
    box.classList.toggle('valid', !msg && !!read(k));
    $(k).setAttribute('aria-invalid', msg ? 'true' : 'false');
  }

  const check = (k) => {
    const m = rules[k](read(k));
    show(k, m);
    return m;
  };

  fields.forEach((k) => {
    const el = $(k);
    if (!el) return;
    el.addEventListener('blur', () => { touched.add(k); check(k); });
    el.addEventListener('input', () => { if (touched.has(k)) check(k); });
  });

  const toggleBtn = $('toggle');
  if (toggleBtn) {
    toggleBtn.addEventListener('click', () => {
      const hidden = $('password').type === 'password';
      $('password').type = hidden ? 'text' : 'password';
      toggleBtn.textContent = hidden ? 'Hide' : 'Show';
      toggleBtn.setAttribute('aria-label', hidden ? 'Hide password' : 'Show password');
      toggleBtn.setAttribute('aria-pressed', String(hidden));
    });
  }

  form.addEventListener('submit', (e) => {
    fields.forEach((k) => touched.add(k));
    const bad = fields.filter((k) => check(k));
    if (bad.length) {
      e.preventDefault();
      $(bad[0]).focus();
      return;
    }
    const btn = $('submit');
    btn.disabled = true;
    btn.textContent = 'Creating account…';
  });
})();
