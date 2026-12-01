"""Lightweight email sender with an in-memory outbox for tests/dev."""

from __future__ import annotations

import logging
import os
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class OutboundEmail:
    to: str
    subject: str
    body: str


class EmailOutbox:
    """Process-local capture of outbound mail (tests + local debugging)."""

    def __init__(self) -> None:
        self.messages: list[OutboundEmail] = []

    def clear(self) -> None:
        self.messages.clear()

    def last_for(self, to: str) -> OutboundEmail | None:
        for message in reversed(self.messages):
            if message.to.lower() == to.lower():
                return message
        return None


outbox = EmailOutbox()


def send_email(*, to: str, subject: str, body: str) -> None:
    message = OutboundEmail(to=to, subject=subject, body=body)
    outbox.messages.append(message)

    smtp_host = os.getenv("SMTP_HOST", "").strip()
    if not smtp_host:
        logger.info("Email (no SMTP configured) to=%s subject=%s", to, subject)
        logger.debug("Email body:\n%s", body)
        return

    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_password = os.getenv("SMTP_PASSWORD", "")
    mail_from = os.getenv("SMTP_FROM", smtp_user or "noreply@localhost")
    use_tls = os.getenv("SMTP_USE_TLS", "true").lower() in {"1", "true", "yes"}

    email = EmailMessage()
    email["From"] = mail_from
    email["To"] = to
    email["Subject"] = subject
    email.set_content(body)

    with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as smtp:
        if use_tls:
            smtp.starttls()
        if smtp_user:
            smtp.login(smtp_user, smtp_password)
        smtp.send_message(email)
