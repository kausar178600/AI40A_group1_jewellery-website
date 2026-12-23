/* Jewellery Nest - reset password logic.
   No backend, no ORM: users, tokens and mails live in localStorage.
   Replace the "mock API" section with real fetch() calls later. */
(function () {
  "use strict";

  /* ---------- Config ---------- */
  var TOKEN_TTL_MINUTES = 15;
  var PASSWORD_RULES = [
    { id: "len",   text: "At least 8 characters",        test: function (p) { return p.length >= 8; } },
    { id: "upper", text: "One uppercase letter",         test: function (p) { return /[A-Z]/.test(p); } },
    { id: "lower", text: "One lowercase letter",         test: function (p) { return /[a-z]/.test(p); } },
    { id: "num",   text: "One number",                   test: function (p) { return /[0-9]/.test(p); } },
    { id: "sym",   text: "One special character (!@#$…)", test: function (p) { return /[^A-Za-z0-9]/.test(p); } }
  ];
  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  /* ---------- Tiny storage helpers ---------- */
  var KEY = "jn_db_v1";
  function load() {
    try { var d = JSON.parse(localStorage.getItem(KEY)); if (d) return d; } catch (e) {}
    return {
      users: [{ email: "demo@jewellerynest.com", password: "Nest@2026!" }],
      tokens: [],
      mails: []
    };
  }
  var db = load();
  function save() { try { localStorage.setItem(KEY, JSON.stringify(db)); } catch (e) {} }
  save();

  function newToken() {
    var a = new Uint8Array(24);
    (window.crypto || window.msCrypto).getRandomValues(a);
    return Array.prototype.map.call(a, function (b) { return ("0" + b.toString(16)).slice(-2); }).join("");
  }

  /* ---------- Mock API ---------- */
  var api = {
    login: function (email, password) {
      return db.users.some(function (u) { return u.email === email && u.password === password; });
    },
    // Creates a token and "sends" an email ONLY when the email matches an account.
    requestReset: function (email) {
      var user = db.users.find(function (u) { return u.email === email.toLowerCase(); });
      if (!user) return false;
      // Invalidate any older unused links for this account
      db.tokens.forEach(function (t) { if (t.email === user.email && !t.used) t.used = true; });
      var token = newToken();
      db.tokens.push({ token: token, email: user.email, expiresAt: Date.now() + TOKEN_TTL_MINUTES * 60000, used: false });
      db.mails.unshift({
        to: user.email,
        subject: "Reset your Jewellery Nest password",
        link: location.href.split("#")[0] + "#reset/" + token,
        token: token,
        at: Date.now()
      });
      save();
      return true;
    },
    checkToken: function (token) {
      var t = db.tokens.find(function (x) { return x.token === token; });
      if (!t) return { ok: false, reason: "This reset link is not valid. Request a new one." };
      if (t.used) return { ok: false, reason: "This reset link has already been used. Request a new one if you still need to reset your password." };
      if (Date.now() > t.expiresAt) return { ok: false, reason: "This reset link has expired. Request a new one." };
      return { ok: true, email: t.email };
    },
    resetPassword: function (token, password) {
      var check = api.checkToken(token);
      if (!check.ok) return check;
      var failed = PASSWORD_RULES.filter(function (r) { return !r.test(password); });
      if (failed.length) return { ok: false, reason: "Password does not meet the rules." };
      var user = db.users.find(function (u) { return u.email === check.email; });
      user.password = password;
      db.tokens.find(function (x) { return x.token === token; }).used = true; // single use
      save();
      return { ok: true };
    }
  };

  /* ---------- DOM helpers ---------- */
  function $(id) { return document.getElementById(id); }
  var views = ["login", "forgot", "sent", "reset", "done", "invalid"];
  function show(name) {
    views.forEach(function (v) { $("view-" + v).hidden = v !== name; });
    var h = $("view-" + name).querySelector("h1");
    if (h) { h.setAttribute("tabindex", "-1"); h.focus({ preventScroll: true }); }
  }
  function setError(inputId, errId, msg) {
    $(errId).textContent = msg || "";
    var inp = $(inputId);
    if (inp) inp.setAttribute("aria-invalid", msg ? "true" : "false");
  }

  /* ---------- Router (#login, #forgot, #reset/<token>) ---------- */
  var currentToken = null;
  function route() {
    var hash = location.hash.replace(/^#/, "");
    if (hash.indexOf("reset/") === 0) {
      currentToken = hash.slice(6);
      var res = api.checkToken(currentToken);
      if (!res.ok) { $("invalid-msg").textContent = res.reason; show("invalid"); return; }
      $("new-password").value = ""; $("confirm-password").value = "";
      setError("confirm-password", "reset-error", "");
      renderRules("");
      show("reset");
    } else if (hash === "forgot") {
      setError("forgot-email", "forgot-error", "");
      show("forgot");
    } else {
      show("login");
    }
  }
  window.addEventListener("hashchange", route);

  /* ---------- Login ---------- */
  $("login-form").addEventListener("submit", function (e) {
    e.preventDefault();
    var email = $("login-email").value.trim().toLowerCase();
    var pass = $("login-password").value;
    if (!email || !pass) { setError(null, "login-error", "Enter your email and password."); return; }
    if (api.login(email, pass)) {
      setError(null, "login-error", "");
      alert("Logged in as " + email + " (demo)");
    } else {
      setError(null, "login-error", "Email or password is incorrect.");
    }
  });

  /* ---------- Forgot password ---------- */
  $("forgot-form").addEventListener("submit", function (e) {
    e.preventDefault();
    var email = $("forgot-email").value.trim();
    if (!email) { setError("forgot-email", "forgot-error", "Enter your email address."); return; }
    if (!EMAIL_RE.test(email)) { setError("forgot-email", "forgot-error", "Enter a valid email address, like name@example.com."); return; }
    setError("forgot-email", "forgot-error", "");
    api.requestReset(email); // link is created only when the email matches
    // Same message either way, so the form does not reveal which emails have accounts
    $("sent-msg").textContent = "If " + email + " matches a Jewellery Nest account, a password reset link is on its way.";
    $("ttl-text").textContent = TOKEN_TTL_MINUTES;
    renderMailbox();
    show("sent");
  });
  $("try-again").addEventListener("click", function () { location.hash = "forgot"; $("forgot-email").value = ""; });

  /* ---------- Reset password ---------- */
  function renderRules(value) {
    $("rules").innerHTML = PASSWORD_RULES.map(function (r) {
      return '<li class="' + (r.test(value) ? "met" : "") + '">' + r.text + "</li>";
    }).join("");
  }
  function allRulesMet(p) { return PASSWORD_RULES.every(function (r) { return r.test(p); }); }
  function updateResetState() {
    var p = $("new-password").value;
    renderRules(p);
    $("reset-btn").disabled = !allRulesMet(p);
  }
  $("new-password").addEventListener("input", updateResetState);
  $("confirm-password").addEventListener("input", function () { setError("confirm-password", "reset-error", ""); });

  $("reset-form").addEventListener("submit", function (e) {
    e.preventDefault();
    var p = $("new-password").value, c = $("confirm-password").value;
    if (!allRulesMet(p)) { setError("confirm-password", "reset-error", "Your password must meet all the rules above."); return; }
    if (p !== c) { setError("confirm-password", "reset-error", "The two passwords do not match."); return; }
    var res = api.resetPassword(currentToken, p);
    if (!res.ok) { $("invalid-msg").textContent = res.reason; show("invalid"); renderMailbox(); return; }
    renderMailbox();
    history.replaceState(null, "", location.pathname + "#done"); // removes the used token from the address bar
    show("done");
  });

  /* ---------- Show / hide password buttons ---------- */
  document.querySelectorAll(".toggle").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var inp = $(btn.getAttribute("data-toggle"));
      var hide = inp.type === "text";
      inp.type = hide ? "password" : "text";
      btn.textContent = hide ? "Show" : "Hide";
    });
  });

  /* ---------- Demo mailbox ---------- */
  function renderMailbox() {
    $("mail-count").textContent = db.mails.length;
    if (!db.mails.length) { $("mail-list").innerHTML = '<p class="hint">No emails yet.</p>'; return; }
    $("mail-list").innerHTML = db.mails.map(function (m, i) {
      var t = db.tokens.find(function (x) { return x.token === m.token; });
      var status = t.used ? "Used" : (Date.now() > t.expiresAt ? "Expired" : "Active");
      return '<div class="mail"><b>' + m.subject + '</b><small>To: ' + m.to + ' · ' + new Date(m.at).toLocaleTimeString() + ' · ' + status + '</small>' +
        'Click to reset: <a href="' + m.link + '">Reset my password</a><br>' +
        (status === "Active" ? '<button type="button" data-expire="' + m.token + '">Make this link expire (demo)</button>' : "") + "</div>";
    }).join("");
  }
  $("mail-list").addEventListener("click", function (e) {
    var tok = e.target.getAttribute && e.target.getAttribute("data-expire");
    if (!tok) return;
    db.tokens.find(function (x) { return x.token === tok; }).expiresAt = Date.now() - 1000;
    save(); renderMailbox();
  });
  $("mailbox-toggle").addEventListener("click", function () {
    var box = $("mailbox"); box.hidden = !box.hidden;
    this.setAttribute("aria-expanded", String(!box.hidden));
    renderMailbox();
  });
  window.addEventListener("storage", function () { db = load(); renderMailbox(); });

  /* ---------- Start ---------- */
  renderMailbox();
  route();
})();