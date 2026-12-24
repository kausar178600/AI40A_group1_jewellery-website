/* JewelNest - reset password client validation & accessibility helpers */
(function () {
  "use strict";

  var PASSWORD_RULES = [
    { id: "len",   text: "At least 8 characters",        test: function (p) { return p.length >= 8; } },
    { id: "upper", text: "One uppercase letter",         test: function (p) { return /[A-Z]/.test(p); } },
    { id: "lower", text: "One lowercase letter",         test: function (p) { return /[a-z]/.test(p); } },
    { id: "num",   text: "One number",                   test: function (p) { return /[0-9]/.test(p); } },
    { id: "sym",   text: "One special character (!@#$…)", test: function (p) { return /[^A-Za-z0-9]/.test(p); } }
  ];
  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  function $(id) { return document.getElementById(id); }

  var forgotForm = $("forgot-form");
  if (forgotForm) {
    forgotForm.addEventListener("submit", function (e) {
      var inp = $("forgot-email");
      var err = $("forgot-error");
      var email = (inp.value || "").trim();
      if (!email) {
        e.preventDefault();
        err.textContent = "Enter your email address.";
        inp.setAttribute("aria-invalid", "true");
        inp.focus();
        return;
      }
      if (!EMAIL_RE.test(email)) {
        e.preventDefault();
        err.textContent = "Enter a valid email address, like name@example.com.";
        inp.setAttribute("aria-invalid", "true");
        inp.focus();
        return;
      }
      err.textContent = "";
      inp.setAttribute("aria-invalid", "false");
    });
  }

  var resetForm = $("reset-form");
  if (resetForm) {
    var newPw = $("new-password");
    var confirmPw = $("confirm-password");
    var rulesList = $("rules");
    var resetErr = $("reset-error");

    function renderRules(val) {
      if (!rulesList) return;
      rulesList.innerHTML = PASSWORD_RULES.map(function (r) {
        return '<li class="' + (r.test(val) ? "met" : "") + '">' + r.text + "</li>";
      }).join("");
    }

    function allRulesMet(p) {
      return PASSWORD_RULES.every(function (r) { return r.test(p); });
    }

    renderRules(newPw.value || "");
    newPw.addEventListener("input", function () {
      renderRules(newPw.value);
      resetErr.textContent = "";
    });
    confirmPw.addEventListener("input", function () {
      resetErr.textContent = "";
    });

    resetForm.addEventListener("submit", function (e) {
      var p = newPw.value;
      var c = confirmPw.value;
      if (!allRulesMet(p)) {
        e.preventDefault();
        resetErr.textContent = "Your password must meet all the rules above.";
        newPw.focus();
        return;
      }
      if (p !== c) {
        e.preventDefault();
        resetErr.textContent = "The two passwords do not match.";
        confirmPw.setAttribute("aria-invalid", "true");
        confirmPw.focus();
      }
    });
  }

  document.querySelectorAll(".toggle").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var inp = $(btn.getAttribute("data-toggle"));
      if (!inp) return;
      var hide = inp.type === "text";
      inp.type = hide ? "password" : "text";
      btn.textContent = hide ? "Show" : "Hide";
    });
  });
})();
