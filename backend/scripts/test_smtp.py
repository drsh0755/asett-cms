"""Standalone SMTP smoke test.

Reads the same .env as the FastAPI app, attempts to send one test email,
and prints SUCCESS or a detailed failure.

Run from the project root:
    python backend/scripts/test_smtp.py drsh0755@gmail.com

The argument is the recipient address — send it to yourself first to
verify delivery before swinging the whole app over.

Exits non-zero on failure so you can chain it in CI later.
"""

from __future__ import annotations

import smtplib
import ssl
import sys
from email.message import EmailMessage
from pathlib import Path

# Make the app importable regardless of where this is run from
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import settings  # noqa: E402


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python backend/scripts/test_smtp.py <recipient@example.com>")
        return 2

    recipient = sys.argv[1].strip()

    print("SMTP test configuration:")
    print(f"  Host:     {settings.SMTP_HOST}")
    print(f"  Port:     {settings.SMTP_PORT}")
    print(f"  User:     {settings.SMTP_USER!r}")
    print(f"  Password: {'<set>' if settings.SMTP_PASSWORD else '<EMPTY!>'}")
    print(f"  TLS:      {settings.SMTP_USE_TLS}")
    print(f"  From:     {settings.SMTP_FROM_EMAIL}")
    print(f"  To:       {recipient}")
    print()

    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        print("FAIL: SMTP_USER or SMTP_PASSWORD is empty in .env.")
        return 1

    msg = EmailMessage()
    msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
    msg["To"] = recipient
    msg["Subject"] = "ASETT SMTP smoke test"
    msg.set_content(
        "If you received this email, the ASETT backend's SMTP "
        "configuration is working correctly.\n\n"
        f"Sent from: {settings.SMTP_FROM_EMAIL}\n"
        f"Host: {settings.SMTP_HOST}:{settings.SMTP_PORT}\n"
    )

    try:
        if settings.SMTP_USE_TLS:
            ctx = ssl.create_default_context()
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as s:
                s.ehlo()
                s.starttls(context=ctx)
                s.ehlo()
                s.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                s.send_message(msg)
        else:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as s:
                if settings.SMTP_USER:
                    s.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                s.send_message(msg)

        print(f"SUCCESS — email sent to {recipient}.")
        print("Check inbox AND spam folder. First sends from a new")
        print("Gmail app password sometimes land in spam.")
        return 0

    except smtplib.SMTPAuthenticationError as e:
        print(f"FAIL: authentication rejected. {e}")
        print()
        print("Most common causes:")
        print("  - App password is wrong or has stray spaces.")
        print("  - 2-Step Verification not enabled on the Gmail account.")
        print("  - You generated the app password from a different account.")
        return 1

    except smtplib.SMTPException as e:
        print(f"FAIL: SMTP error: {type(e).__name__}: {e}")
        return 1

    except OSError as e:
        print(f"FAIL: network/connection error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())