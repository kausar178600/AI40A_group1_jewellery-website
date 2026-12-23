"""Authentication blueprint and controller (US-01, US-02, US-03, US-04)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from flask import Blueprint, current_app, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app.controllers.base_controller import BaseController
from app.models.token_model import (
    EmailVerificationTokenModel,
    PasswordResetTokenModel,
)
from app.models.user_model import LoginAttemptModel, RoleModel, UserModel
from app.services.mail_service import MailService
from app.services.security import (
    clean_phone,
    clear_auth_session,
    generate_token_pair,
    guest_only,
    hash_token,
    normalize_email,
    validate_email,
    validate_name,
    validate_password_strength,
    validate_phone,
)

auth_bp = Blueprint("auth", __name__)


def _is_safe_next_url(target: str | None) -> bool:
    """Allow only local relative paths for post-login redirect."""
    if not target:
        return False
    parsed = urlparse(target)
    return not parsed.scheme and not parsed.netloc and target.startswith("/") and not target.startswith("//")


class AuthController(BaseController):
    """Handles registration, email verification, login/logout, and password reset."""

    def _send_verification_email(self, user: dict) -> None:
        raw_token, token_hash = generate_token_pair()
        ttl_hours = int(current_app.config.get("EMAIL_VERIFICATION_TTL_HOURS", 24))
        EmailVerificationTokenModel(self.db).issue_for_user(
            user_id=user["id"],
            token_hash=token_hash,
            ttl_hours=ttl_hours,
        )
        verify_url = url_for("auth.verify_email", token=raw_token, _external=True)
        body = (
            f"Hi {user['full_name']},\n\n"
            f"Confirm your JewelNest email address by opening the link below "
            f"(valid for {ttl_hours} hours, single-use):\n{verify_url}\n"
        )
        MailService(self.db, current_app.config).send_mail(
            recipient_email=user["email"],
            subject="Confirm your JewelNest email address",
            body_text=body,
            action_url=verify_url,
            mail_type="email_verification",
        )

    def _send_reset_email(self, user: dict) -> None:
        raw_token, token_hash = generate_token_pair()
        ttl_minutes = int(current_app.config.get("PASSWORD_RESET_TTL_MINUTES", 30))
        PasswordResetTokenModel(self.db).issue_for_user(
            user_id=user["id"],
            token_hash=token_hash,
            ttl_minutes=ttl_minutes,
        )
        reset_url = url_for("auth.reset_password", token=raw_token, _external=True)
        body = (
            f"Hi {user['full_name']},\n\n"
            f"Reset your JewelNest password using this single-use link "
            f"(expires in {ttl_minutes} minutes):\n{reset_url}\n\n"
            "If you did not request a password reset, you can safely ignore this message."
        )
        MailService(self.db, current_app.config).send_mail(
            recipient_email=user["email"],
            subject="Reset your JewelNest password",
            body_text=body,
            action_url=reset_url,
            mail_type="password_reset",
        )

    def register(self):
        if request.method == "GET":
            return self.render(
                "register.html",
                form_data={},
                errors={},
                created_account=None,
            )

        name = (request.form.get("name") or "").strip()
        email = normalize_email(request.form.get("email") or "")
        phone = (request.form.get("phone") or "").strip()
        password = request.form.get("password") or ""

        errors: dict[str, str] = {}
        if err := validate_name(name):
            errors["name"] = err
        if err := validate_email(email):
            errors["email"] = err
        if err := validate_phone(phone):
            errors["phone"] = err
        pw_errors = validate_password_strength(password)
        if pw_errors:
            errors["password"] = pw_errors[0]

        user_model = UserModel(self.db)
        if "email" not in errors and user_model.find_by_email(email):
            errors["email"] = (
                "This email address is already registered. Log in, or use a different email."
            )

        if errors:
            return self.render(
                "register.html",
                status_code=400,
                form_data={"name": name, "email": email, "phone": phone},
                errors=errors,
                created_account=None,
            )

        customer_role = RoleModel(self.db).find_by_name("customer")
        if not customer_role:
            role_id = RoleModel(self.db).create(
                {"name": "customer", "description": "Registered jewellery shopper"}
            )
        else:
            role_id = customer_role["id"]

        pw_hash = generate_password_hash(password)
        user_id = user_model.create_customer(
            full_name=name,
            email=email,
            phone=clean_phone(phone),
            password_hash=pw_hash,
            role_id=role_id,
        )
        user = user_model.find_with_role(user_id)
        self._send_verification_email(user)
        self.notify_user(
            user_id=user_id,
            event_type="account_created",
            title="Welcome to JewelNest",
            message="Your account was created. Please verify your email address within 24 hours.",
        )
        self.log_activity(
            action="CUSTOMER_REGISTERED",
            details=f"Registered customer account {user['customer_code']}.",
            user_id=user_id,
            actor_role="customer",
            entity_type="user",
            entity_id=user_id,
        )
        self.flash_success(
            "Account created! A verification link has been sent to your email address."
        )
        return self.render(
            "register.html",
            status_code=201,
            form_data={},
            errors={},
            created_account=user,
        )

    def verify_email(self):
        raw_token = (request.args.get("token") or "").strip()
        if not raw_token:
            return self.render(
                "emailverification.html",
                view="status",
                error_title="",
                error_message="",
            )

        token_model = EmailVerificationTokenModel(self.db)
        status, token_row = token_model.evaluate_token(hash_token(raw_token))

        if status == "invalid":
            return self.render(
                "emailverification.html",
                status_code=400,
                view="error",
                error_title="Link not valid",
                error_message="We could not match this verification link to an account. Request a new link to continue.",
            )
        if status == "used":
            return self.render(
                "emailverification.html",
                status_code=400,
                view="error",
                error_title="Link already used",
                error_message="This verification link has already been used. Request a new link if your account is not yet verified.",
            )
        if status == "expired":
            return self.render(
                "emailverification.html",
                status_code=400,
                view="error",
                error_title="Link expired",
                error_message="This verification link is older than 24 hours. Request a new link to continue.",
            )

        user_id = int(token_row["user_id"])
        token_model.mark_used(int(token_row["id"]))
        token_model.invalidate_open_tokens(user_id)
        UserModel(self.db).mark_email_verified(user_id)

        self.notify_user(
            user_id=user_id,
            event_type="email_verified",
            title="Email verified",
            message="Your email address has been verified successfully.",
        )
        self.log_activity(
            action="EMAIL_VERIFIED",
            details="Customer verified email address.",
            user_id=user_id,
            actor_role="customer",
            entity_type="user",
            entity_id=user_id,
        )
        self.flash_success("Your email address is now verified.")
        return self.render(
            "emailverification.html",
            view="success",
            error_title="",
            error_message="",
        )

    def resend_verification(self):
        user_model = UserModel(self.db)
        target_user = None

        if self.current_user:
            target_user = user_model.find_with_role(self.current_user["id"])
        else:
            email = normalize_email(request.form.get("email") or "")
            if err := validate_email(email):
                self.flash_error(err)
                return self.redirect_to("auth.verify_email")
            target_user = user_model.find_by_email(email)

        if target_user:
            if target_user.get("is_email_verified"):
                self.flash_info("Your email address is already verified.")
            else:
                self._send_verification_email(target_user)
                self.log_activity(
                    action="VERIFICATION_RESENT",
                    details="Verification email re-sent.",
                    user_id=target_user["id"],
                    actor_role=target_user.get("role_name", "customer"),
                    entity_type="user",
                    entity_id=target_user["id"],
                )
                self.flash_success("A new verification link has been sent (valid for 24 hours).")
        else:
            # Neutral response for unauthenticated email submissions
            self.flash_info(
                "If that email matches an unverified JewelNest account, a new verification link has been sent."
            )

        if self.current_user:
            return self.redirect_to("profile.account")
        return self.render("emailverification.html", view="sent", error_title="", error_message="")

    def login(self):
        next_url = request.args.get("next") or request.form.get("next") or ""
        if request.method == "GET":
            return self.render(
                "loginandlayout.html",
                error_message="",
                email_value="",
                next_url=next_url if _is_safe_next_url(next_url) else "",
            )

        email = normalize_email(request.form.get("email") or "")
        password = request.form.get("password") or ""
        if not email or not password:
            return self.render(
                "loginandlayout.html",
                status_code=400,
                error_message="Enter your email address and password.",
                email_value=email,
                next_url=next_url,
            )

        user_model = UserModel(self.db)
        attempt_model = LoginAttemptModel(self.db)
        ip_addr = self.client_ip()
        max_attempts = int(current_app.config.get("LOGIN_MAX_ATTEMPTS", 5))
        lock_minutes = int(current_app.config.get("LOGIN_LOCKOUT_MINUTES", 15))

        user = user_model.find_by_email(email)
        now_utc = datetime.now(timezone.utc).replace(tzinfo=None)

        if user and user.get("locked_until"):
            locked_until = user["locked_until"]
            if isinstance(locked_until, str):
                locked_until = datetime.strptime(locked_until, "%Y-%m-%d %H:%M:%S")
            if locked_until > now_utc:
                remaining_min = max(1, int((locked_until - now_utc).total_seconds() // 60) + 1)
                return self.render(
                    "loginandlayout.html",
                    status_code=429,
                    error_message=(
                        f"Too many failed login attempts. Please try again in {remaining_min} minute(s)."
                    ),
                    email_value=email,
                    next_url=next_url,
                )
            user_model.clear_lockout(user["id"])

        recent_failures = attempt_model.count_recent_failures(email, window_minutes=lock_minutes)
        if recent_failures >= max_attempts:
            return self.render(
                "loginandlayout.html",
                status_code=429,
                error_message=(
                    f"Too many failed login attempts. Please wait {lock_minutes} minutes before trying again."
                ),
                email_value=email,
                next_url=next_url,
            )

        valid_credentials = bool(
            user
            and user.get("is_active")
            and check_password_hash(user["password_hash"], password)
        )

        if not valid_credentials:
            attempt_model.record_attempt(
                email=email,
                ip_address=ip_addr,
                was_successful=False,
                user_id=user["id"] if user else None,
            )
            new_failures = recent_failures + 1
            if new_failures >= max_attempts:
                if user:
                    user_model.lock_until(user["id"], now_utc + timedelta(minutes=lock_minutes))
                self.log_activity(
                    action="LOGIN_LOCKOUT",
                    details=f"Temporary {lock_minutes}-minute lockout triggered for {email}.",
                    user_id=user["id"] if user else None,
                    actor_role=user.get("role_name", "guest") if user else "guest",
                    entity_type="user",
                    entity_id=user["id"] if user else None,
                )
                return self.render(
                    "loginandlayout.html",
                    status_code=429,
                    error_message=(
                        f"Account temporarily locked after {max_attempts} failed attempts. "
                        f"Please try again in {lock_minutes} minutes."
                    ),
                    email_value=email,
                    next_url=next_url,
                )

            return self.render(
                "loginandlayout.html",
                status_code=401,
                error_message="Invalid email or password",
                email_value=email,
                next_url=next_url,
            )

        attempt_model.record_attempt(
            email=email,
            ip_address=ip_addr,
            was_successful=True,
            user_id=user["id"],
        )
        user_model.clear_lockout(user["id"])

        clear_auth_session()
        session["user_id"] = user["id"]
        session["role_name"] = user["role_name"]
        session.permanent = True

        self.log_activity(
            action="LOGIN_SUCCESS",
            details="User logged in successfully.",
            user_id=user["id"],
            actor_role=user["role_name"],
            entity_type="user",
            entity_id=user["id"],
        )
        self.flash_success(f"Welcome back, {user['full_name']}!")
        if _is_safe_next_url(next_url):
            return redirect(next_url)
        return self.redirect_to("profile.account")

    def logout(self):
        if self.current_user:
            self.log_activity(
                action="LOGOUT",
                details="User logged out.",
                user_id=self.current_user["id"],
                actor_role=self.current_user["role_name"],
                entity_type="user",
                entity_id=self.current_user["id"],
            )
        clear_auth_session()
        self.flash_info("You have been logged out.")
        return self.redirect_to("auth.login")

    def forgot_password(self):
        ttl_minutes = int(current_app.config.get("PASSWORD_RESET_TTL_MINUTES", 30))
        if request.method == "GET":
            return self.render(
                "passwordreset.html",
                view="forgot",
                ttl_minutes=ttl_minutes,
                error_message="",
                submitted_email="",
            )

        email = normalize_email(request.form.get("email") or "")
        if err := validate_email(email):
            return self.render(
                "passwordreset.html",
                status_code=400,
                view="forgot",
                ttl_minutes=ttl_minutes,
                error_message=err,
                submitted_email=email,
            )

        # Rate-limit reset requests per email (max 5 in 15 min) while still keeping neutral UI response
        recent = self.db.query_one(
            "SELECT COUNT(*) AS cnt FROM password_reset_tokens prt "
            "JOIN users u ON u.id = prt.user_id "
            "WHERE LOWER(u.email) = LOWER(%s) AND prt.created_at >= %s",
            (email, (datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=15)).strftime("%Y-%m-%d %H:%M:%S")),
        )
        recent_count = int(recent["cnt"]) if recent else 0

        user = UserModel(self.db).find_by_email(email)
        if user and user.get("is_active") and recent_count < 5:
            self._send_reset_email(user)
            self.log_activity(
                action="PASSWORD_RESET_REQUESTED",
                details="Password reset link generated and queued.",
                user_id=user["id"],
                actor_role=user.get("role_name", "customer"),
                entity_type="user",
                entity_id=user["id"],
            )

        # Always show the exact same neutral message regardless of whether the email exists
        return self.render(
            "passwordreset.html",
            view="sent",
            ttl_minutes=ttl_minutes,
            error_message="",
            submitted_email=email,
        )

    def reset_password(self, token: str):
        ttl_minutes = int(current_app.config.get("PASSWORD_RESET_TTL_MINUTES", 30))
        token_model = PasswordResetTokenModel(self.db)
        status, token_row = token_model.evaluate_token(hash_token(token))

        if status != "valid":
            reason_map = {
                "invalid": "This reset link is not valid. Request a new one.",
                "used": "This reset link has already been used. Request a new one if you still need to reset your password.",
                "expired": f"This reset link has expired (links are valid for {ttl_minutes} minutes). Request a new one.",
            }
            return self.render(
                "passwordreset.html",
                status_code=400,
                view="invalid",
                ttl_minutes=ttl_minutes,
                error_message=reason_map.get(status, reason_map["invalid"]),
                token=token,
            )

        if request.method == "GET":
            return self.render(
                "passwordreset.html",
                view="reset",
                ttl_minutes=ttl_minutes,
                error_message="",
                token=token,
            )

        new_password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""

        pw_errors = validate_password_strength(new_password)
        if pw_errors:
            return self.render(
                "passwordreset.html",
                status_code=400,
                view="reset",
                ttl_minutes=ttl_minutes,
                error_message=pw_errors[0],
                token=token,
            )

        if new_password != confirm_password:
            return self.render(
                "passwordreset.html",
                status_code=400,
                view="reset",
                ttl_minutes=ttl_minutes,
                error_message="The two passwords do not match.",
                token=token,
            )

        user_id = int(token_row["user_id"])
        UserModel(self.db).update_password(user_id, generate_password_hash(new_password))
        token_model.mark_used(int(token_row["id"]))
        token_model.invalidate_open_tokens(user_id)

        self.notify_user(
            user_id=user_id,
            event_type="password_changed",
            title="Password updated",
            message="Your JewelNest account password was reset successfully.",
        )
        self.log_activity(
            action="PASSWORD_RESET_COMPLETED",
            details="Password reset completed and remaining reset tokens invalidated.",
            user_id=user_id,
            actor_role="customer",
            entity_type="user",
            entity_id=user_id,
        )
        return self.render(
            "passwordreset.html",
            view="done",
            ttl_minutes=ttl_minutes,
            error_message="",
            token="",
        )


_controller = AuthController()


@auth_bp.route("/register", methods=["GET", "POST"])
@guest_only
def register():
    return _controller.register()


@auth_bp.route("/verify-email", methods=["GET"])
def verify_email():
    return _controller.verify_email()


@auth_bp.route("/resend-verification", methods=["POST"])
def resend_verification():
    return _controller.resend_verification()


@auth_bp.route("/login", methods=["GET", "POST"])
@guest_only
def login():
    return _controller.login()


@auth_bp.route("/logout", methods=["POST"])
def logout():
    return _controller.logout()


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    return _controller.forgot_password()


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token: str):
    return _controller.reset_password(token)
