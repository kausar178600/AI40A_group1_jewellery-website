/* Email verification flow (front-end demo).
   In a real system, steps marked "SERVER" run on your backend. */

const STORE_KEY = "trek_account";
const LINK_LIFETIME_MS = 24 * 60 * 60 * 1000; // 24 hours

const $ = (id) => document.getElementById(id);
const views = ["register", "sent", "success", "error"];

/* ---------- storage helpers (SERVER: database) ---------- */
const loadAccount = () => {
  try { return JSON.parse(localStorage.getItem(STORE_KEY)); } catch { return null; }
};
const saveAccount = (acc) => {
  try { localStorage.setItem(STORE_KEY, JSON.stringify(acc)); } catch {}
};

/* ---------- UI helpers ---------- */
function show(name) {
  views.forEach((v) => { $("view-" + v).hidden = v !== name; });
}

function updateBadge() {
  const acc = loadAccount();
  const badge = $("statusBadge");
  if (!acc)              { badge.dataset.state = "none";     badge.textContent = "No account yet"; }
  else if (acc.verified) { badge.dataset.state = "verified"; badge.textContent = "Verified"; }
  else                   { badge.dataset.state = "pending";  badge.textContent = "Email not verified"; }
}

function makeToken() {
  const bytes = new Uint8Array(16);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

/* ---------- Step 1: register and send link (SERVER) ---------- */
function issueLink(acc) {
  acc.token = makeToken();
  acc.tokenExpires = Date.now() + LINK_LIFETIME_MS;
  acc.tokenUsed = false;
  saveAccount(acc);
}

function showSent(acc) {
  const url = new URL(location.href);
  url.search = "?token=" + acc.token;
  url.hash = "";
  $("sentTo").textContent = acc.email;
  $("mailTo").textContent = acc.email;
  $("mailName").textContent = acc.name;
  $("verifyLink").href = url.toString();
  show("sent");
}

// Button click instead of a form submit
$("registerBtn").addEventListener("click", () => {
  const name = $("name").value.trim();
  const email = $("email").value.trim();
  const err = $("registerError");
  const valid = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);

  $("email").removeAttribute("aria-invalid");
  err.textContent = "";

  if (!name) { err.textContent = "Enter your full name."; return; }
  if (!valid) {
    err.textContent = "Enter a valid email address, like name@example.com.";
    $("email").setAttribute("aria-invalid", "true");
    return;
  }

  const acc = { name, email, verified: false };
  issueLink(acc);
  updateBadge();
  showSent(acc);
});

/* ---------- Step 2: validate link (SERVER) ---------- */
function checkToken(token) {
  const acc = loadAccount();
  if (!acc || acc.token !== token)   return { ok: false, reason: "invalid" };
  if (acc.tokenUsed || acc.verified) return { ok: false, reason: "used" };
  if (Date.now() > acc.tokenExpires) return { ok: false, reason: "expired" };

  // Valid: mark verified and burn the token so it cannot be reused.
  acc.verified = true;
  acc.tokenUsed = true;
  saveAccount(acc);
  return { ok: true };
}

const ERRORS = {
  expired: ["Link expired", "This verification link is older than 24 hours. Request a new one to continue."],
  used:    ["Link already used", "This link was used before. If your account is already verified, you can go to your account. Otherwise, request a new link."],
  invalid: ["Link not valid", "We could not match this link to an account. Request a new link to continue."],
};

function showError(reason) {
  const [title, msg] = ERRORS[reason] || ERRORS.invalid;
  $("errorTitle").textContent = title;
  $("errorMsg").textContent = msg;
  show("error");
}

/* ---------- Buttons ---------- */
$("resendBtn").addEventListener("click", () => {
  const acc = loadAccount();
  history.replaceState(null, "", location.pathname);
  if (!acc) { show("register"); return; }
  if (acc.verified) { show("success"); return; }
  issueLink(acc);
  showSent(acc);
});

$("expireBtn").addEventListener("click", () => {
  const acc = loadAccount();
  if (acc) { acc.tokenExpires = Date.now() - 1000; saveAccount(acc); }
  $("expireBtn").textContent = "Link set to expired. Click Verify.";
});

$("resetBtn").addEventListener("click", () => {
  try { localStorage.removeItem(STORE_KEY); } catch {}
  history.replaceState(null, "", location.pathname);
  location.reload();
});

$("goHome").addEventListener("click", () => {
  history.replaceState(null, "", location.pathname);
  alert("Redirect to the customer dashboard here.");
});

/* ---------- Page load ---------- */
(function init() {
  const token = new URLSearchParams(location.search).get("token");
  updateBadge();

  if (token) {
    const result = checkToken(token);
    updateBadge();
    result.ok ? show("success") : showError(result.reason);
    return;
  }

  const acc = loadAccount();
  if (acc && acc.verified) show("success");
  else if (acc) showSent(acc);
  else show("register");
})();