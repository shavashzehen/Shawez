from __future__ import annotations

import smtplib
from email.message import EmailMessage

from nova.memory import add_log


def send_email_smtp(
    smtp_host: str,
    smtp_port: int,
    username: str,
    password: str,
    to_email: str,
    subject: str,
    body: str,
) -> str:
    msg = EmailMessage()
    msg["From"] = username
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as server:
        server.starttls()
        server.login(username, password)
        server.send_message(msg)

    status = f"Email sent to {to_email}"
    add_log("info", status)
    return status
