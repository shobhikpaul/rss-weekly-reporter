"""
emailer.py — Sends the HTML report via SMTP.
"""

import os
import smtplib
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)


def send_report(html_path: str, executive_summary: str, config: dict) -> bool:
    """
    Send the HTML report as an email attachment (and inline HTML body).

    Returns True on success, False on failure.
    """
    email_cfg = config.get("email", {})

    if not email_cfg.get("use_email", False):
        logger.info("Email sending disabled in config — skipping.")
        return False

    smtp_host = email_cfg.get("smtp_host", "smtp.gmail.com")
    smtp_port = email_cfg.get("smtp_port", 587)
    use_tls = email_cfg.get("use_tls", True)
    sender = email_cfg.get("sender_address", "")
    recipients = email_cfg.get("recipients", [])
    subject_template = email_cfg.get("subject", "Weekly Intelligence Briefing — {date}")
    password = os.getenv("EMAIL_PASSWORD", "")

    if not sender:
        logger.error("No sender_address set in config — cannot send email.")
        return False
    if not recipients:
        logger.error("No recipients set in config — cannot send email.")
        return False
    if not password:
        logger.error("EMAIL_PASSWORD not set in .env — cannot send email.")
        return False

    now = datetime.now(timezone.utc)
    subject = subject_template.format(date=now.strftime("%B %d, %Y"))

    # Read the HTML file
    html_content = Path(html_path).read_text(encoding="utf-8")

    # Build MIME message
    msg = MIMEMultipart("mixed")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)

    # Inline HTML body (alternative part)
    body_part = MIMEText(html_content, "html", "utf-8")
    msg.attach(body_part)

    # Attach the HTML file
    filename = Path(html_path).name
    with open(html_path, "rb") as f:
        attachment = MIMEBase("application", "octet-stream")
        attachment.set_payload(f.read())
    encoders.encode_base64(attachment)
    attachment.add_header("Content-Disposition", f'attachment; filename="{filename}"')
    msg.attach(attachment)

    try:
        logger.info("Connecting to %s:%s …", smtp_host, smtp_port)
        with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
            if use_tls:
                server.starttls()
            server.login(sender, password)
            server.sendmail(sender, recipients, msg.as_string())

        logger.info("Email sent to: %s", ", ".join(recipients))
        return True

    except smtplib.SMTPAuthenticationError:
        logger.error(
            "SMTP authentication failed. Check your EMAIL_PASSWORD "
            "(Gmail users need an App Password — see .env.example)."
        )
    except smtplib.SMTPException as e:
        logger.error("SMTP error: %s", e)
    except Exception as e:
        logger.error("Unexpected email error: %s", e)

    return False
