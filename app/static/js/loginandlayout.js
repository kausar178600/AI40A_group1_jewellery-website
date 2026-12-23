/* Customer login (front-end demo).
   In a real system, the steps marked "SERVER" run on your backend,
   and the session is an HTTP-only cookie, not sessionStorage. */

const USERS_KEY   = "jewel_users";
const SESSION_KEY = "jewel_session";
const $ = (id) => document.getElementById(id);

/* ---------- password hashing (SERVER: use bcrypt/argon2) ---------- */
async function hash(text) {
  if (!window.crypto || !crypto.subtle) return btoa(text); // demo fallback only
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return Array.from(new Uint8Array(buf), (b) => b.toString(16).padStart(2, "0")).join("");
}

/* ---------- registered users (SERVER: database) ---------- */
async function loadUsers() {
  let users = null;
  try { users = JSON.parse(localStorage.getItem(USERS_KEY)); } catch {}
  if (!users) {
    // Seed one registered customer so the demo works out of the box
    users = [{ name: "Sita Gurung", email: "demo@example.com", passwordHash: await hash("Trek@1234") }];
    try { localStorage.setItem(USERS_KEY, JSON.stringify(users)); } catch {}
  }
  return users;
}

/* ---------- session ---------- */
const getSession = () => {
  try { return JSON.parse(sessionStorage.getItem(SESSION_KEY)); } catch { return null; }
};
const setSession = (user) => {
  try { sessionStorage.setItem(SESSION_KEY, JSON.stringify({ name: user.name, email: user.email })); } catch {}
};
const clearSession = () => {
  try { sessionStorage.removeItem(SESSION_KEY); } catch {}
};

/* ---------- guard: runs first on every page ---------- */
const page = document.body.dataset.page;
const session = getSession();

if (page === "protected" && !session) {
  // Unauthenticated: send to login. replace() keeps the protected page out of history.
  location.replace("login.html?reason=login-required");
} else if (page === "login" && session) {
  // Already logged in: skip the login page
  location.replace("account.html");
}

/* ---------- login page ---------- */
if (page === "login") {
  const err = $("loginError");

  if (new URLSearchParams(location.search).get("reason") === "login-required") {
    const n = $("notice");
    n.textContent = "Log in to view your account.";
    n.hidden = false;
  }

  async function attemptLogin() {
    const email = $("email").value.trim().toLowerCase();
    const password = $("password").value;
    err.textContent = "";
    $("email").removeAttribute("aria-invalid");
    $("password").removeAttribute("aria-invalid");

    if (!email || !password) {
      err.textContent = "Enter your email address and password.";
      return;
    }

    $("loginBtn").disabled = true;
    const users = await loadUsers();
    const user = users.find((u) => u.email === email);
    const ok = user && user.passwordHash === (await hash(password));
    $("loginBtn").disabled = false;

    if (!ok) {
      // One message for both cases: never reveal which field was wrong
      err.textContent = "The email or password is incorrect. Check your details and try again.";
      $("email").setAttribute("aria-invalid", "true");
      $("password").setAttribute("aria-invalid", "true");
      $("password").value = "";
      return;
    }

    setSession(user);
    location.href = "account.html";
  }

  $("loginBtn").addEventListener("click", attemptLogin);
  ["email", "password"].forEach((id) =>
    $(id).addEventListener("keydown", (e) => { if (e.key === "Enter") attemptLogin(); })
  );
}

/* ---------- protected account page ---------- */
if (page === "protected" && session) {
  $("userName").textContent = session.name.split(" ")[0];
  $("pName").textContent = session.name;
  $("pEmail").textContent = session.email;
  document.body.classList.remove("checking");

  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((t) => {
        const active = t === tab;
        t.classList.toggle("active", active);
        t.setAttribute("aria-selected", active);
      });
      document.querySelectorAll(".panel").forEach((p) => {
        p.hidden = p.id !== "tab-" + tab.dataset.tab;
      });
    });
  });

  $("logoutBtn").addEventListener("click", () => {
    clearSession();
    location.replace("login.html");
  });
}

/* Back/forward cache: re-check the session when a page is restored */
window.addEventListener("pageshow", (e) => {
  if (e.persisted && page === "protected" && !getSession()) {
    location.replace("login.html?reason=login-required");
  }
});