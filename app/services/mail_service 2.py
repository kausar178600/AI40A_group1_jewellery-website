"""Mail service supporting development outbox + console printing and optional SMTP."""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.models.notification_model import EmailOutboxModel
from app.services.database import Database

logger = logging.getLogger(__name__)


class MailService:
    """Dispatches transactional links to email_outbox + console (or SMTP when enabled)."""

    def __init__(self, db: Database, config: dict) -> None:
        self.db = db
        self.config = config
        self.outbox = EmailOutboxModel(db)

    def send_mail(
        self,
        recipient_email: str,
        subject: str,
        body_text: str,
        action_url: str = "",
        mail_type: str = "general",
    ) -> int:
        """Record email in email_outbox and print to console or deliver over SMTP."""
        mode = (self.config.get("MAIL_MODE") or "console").strip().lower()
        status = "logged"

        if mode == "smtp":
            try:
                self._send_via_smtp(recipient_email, subject, body_text)
                status = "sent_smtp"
            except Exception as exc:
                logger.error("SMTP delivery failed for %s: %s", recipient_email, exc)
                status = "smtp_failed"
        else:
            print(
                f"\n[JewelNest Mail Outbox | {mail_type.upper()}]\n"
                f"To: {recipient_email}\n"
                f"Subject: {subject}\n"
                f"Link: {action_url}\n"
                f"{body_text}\n",
                flush=True,
            )

        outbox_id = self.outbox.create(
            {
                "recipient_email": recipient_email.strip().lower(),
                "subject": subject[:200],
                "body_text": body_text,
                "action_url": action_url[:500],
                "mail_type": mail_type[:40],
                "status": status,
            }
        )
        return outbox_id

    def _send_via_smtp(self, recipient_email: str, subject: str, body_text: str) -> None:
        msg = EmailMessage()
        msg["From"] = self.config.get("MAIL_FROM", "no-reply@jewelnest.local")
        msg["To"] = recipient_email
        msg["Subject"] = subject
        msg.set_content(body_text)

        host = self.config.get("SMTP_HOST", "localhost")
        port = int(self.config.get("SMTP_PORT", 1025))
        use_tls = bool(self.config.get("SMTP_USE_TLS", False))
        username = self.config.get("SMTP_USERNAME") or ""
        password = self.config.get("SMTP_PASSWORD") or ""

        with smtplib.SMTP(host, port, timeout=10) as server:
            if use_tls:
                server.starttls()
            if username and password:
                server.login(username, password)
            server.send_message(msg)
