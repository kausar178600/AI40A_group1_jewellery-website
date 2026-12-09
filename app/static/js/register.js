'use strict';

const LOGIN_URL = '../jewellery-nest-app/index.html#/login'; // change to your login page
const KEY = 'jn.users';

const $ = id => document.getElementById(id);
const form = $('regForm');
const fields = ['name', 'email', 'phone', 'password'];
const touched = new Set();

/* ---------- storage ---------- */
const loadUsers = () => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return []; } };
const saveUsers = users => localStorage.setItem(KEY, JSON.stringify(users));

/* ---------- validation rules ---------- */
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const cleanPhone = v => v.replace(/[\s\-()]/g, '');

const rules = {
  name(v) {
    if (!v) return 'Enter your full name.';
    if (v.length < 2) return 'Your name must be at least 2 characters.';
    if (!/^[\p{L}][\p{L}\s.'-]*$/u.test(v)) return 'Use letters, spaces, hyphens or apostrophes only.';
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
    if (!/[A-Za-z]/.test(v) || !/\d/.test(v)) return 'Include at least one letter and one number.';
    return '';
  }
};

const read = k => (k === 'password' ? $(k).value : $(k).value.trim());

function show(k, msg) {
  $('e-' + k).textContent = msg;
  const box = $('f-' + k);
  box.classList.toggle('invalid', !!msg);
  box.classList.toggle('valid', !msg && !!read(k));
  $(k).setAttribute('aria-invalid', msg ? 'true' : 'false');
}
const check = k => { const m = rules[k](read(k)); show(k, m); return m; };
const banner = msg => { const b = $('banner'); b.textContent = msg; b.hidden = !msg; };

/* live feedback once a field has been visited */
fields.forEach(k => {
  $(k).addEventListener('blur', () => { touched.add(k); check(k); });
  $(k).addEventListener('input', () => { if (touched.has(k)) check(k); });
});

/* show / hide password */
$('toggle').addEventListener('click', () => {
  const hidden = $('password').type === 'password';
  $('password').type = hidden ? 'text' : 'password';
  $('toggle').textContent = hidden ? 'Hide' : 'Show';
  $('toggle').setAttribute('aria-label', hidden ? 'Hide password' : 'Show password');
  $('toggle').setAttribute('aria-pressed', String(hidden));
});

/* ---------- password hashing: PBKDF2-SHA256 + random salt (never store plain text) ---------- */
async function hashPassword(pw) {
  if (!window.crypto || !crypto.subtle) throw new Error('hashing-unavailable');
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const key = await crypto.subtle.importKey('raw', new TextEncoder().encode(pw), 'PBKDF2', false, ['deriveBits']);
  const bits = await crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt, iterations: 100000 }, key, 256);
  const b64 = buf => btoa(String.fromCharCode(...new Uint8Array(buf)));
  return { salt: b64(salt), hash: b64(bits) };
}

/* unique customer id: CUS-XXXXXX, re-rolled if it already exists */
function newId(users) {
  let id;
  do { id = 'CUS-' + Math.random().toString(36).slice(2, 8).toUpperCase(); } while (users.some(u => u.id === id));
  return id;
}

/* ---------- submit ---------- */
form.addEventListener('submit', async e => {
  e.preventDefault();
  banner('');
  fields.forEach(k => touched.add(k));

  // 1. Required fields and email format are validated before submission
  const bad = fields.filter(k => check(k));
  if (bad.length) { $(bad[0]).focus(); return; }

  const btn = $('submit');
  btn.disabled = true; btn.textContent = 'Creating account…';
  try {
    // 2. Duplicate email is rejected with a clear message (case-insensitive)
    const email = read('email').toLowerCase();
    const users = loadUsers();
    if (users.some(u => (u.email || '').toLowerCase() === email)) {
      show('email', 'This email address is already registered. Log in, or use a different email.');
      $('email').focus();
      return;
    }

    // 3. A unique customer account is created
    const secret = await hashPassword($('password').value);
    const account = {
      id: newId(users),
      name: read('name'),
      email,
      phone: cleanPhone(read('phone')),
      role: 'customer',
      emailVerified: false,
      address: '',
      status: 'Active',
      created: new Date().toISOString(),
      ...secret
    };
    saveUsers([...users, account]);
    showDone(account);
  } catch (err) {
    banner(err.message === 'hashing-unavailable'
      ? 'Secure password storage is unavailable here. Open this page over https or localhost.'
      : 'We could not save your account. Check that browser storage is enabled and try again.');
  } finally {
    btn.disabled = false; btn.textContent = 'Create account';
  }
});

function showDone(a) {
  form.reset();
  fields.forEach(k => { show(k, ''); $('f-' + k).classList.remove('valid'); });
  touched.clear();
  $('formView').hidden = true;
  $('doneView').hidden = false;
  $('doneMsg').textContent = 'Welcome to Jewellery Nest, ' + a.name + '. Your account has been created and your details are saved.';
  $('doneId').textContent = a.id;
  $('doneEmail').textContent = a.email;
  $('doneTitle').focus();
}

$('loginLink').href = $('doneLogin').href = LOGIN_URL;
