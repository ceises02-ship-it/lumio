import json
import smtplib
import ssl
import urllib.error
import urllib.request
from email.message import EmailMessage

from flask import current_app


def send_with_brevo_api(to, subject, body):
    """Sends over HTTPS (port 443). Free Render services block SMTP, but allow this."""
    config = current_app.config
    payload = json.dumps({
        "sender": {"name": "Lumio", "email": config["MAIL_SENDER"]},
        "to": [{"email": to}],
        "subject": subject,
        "textContent": body,
    }).encode()
    request = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email", data=payload, method="POST",
        headers={"api-key": config["BREVO_API_KEY"], "content-type": "application/json",
                 "accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=10):
            pass
    except urllib.error.HTTPError as error:
        # Brevo explains why it refused (the reply never contains your key).
        raise RuntimeError(f"Brevo refused the email: {error.code} {error.read()[:300]!r}") from None


def send_with_smtp(to, subject, body):
    config = current_app.config
    message = EmailMessage()
    message["From"] = config["MAIL_SENDER"]
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    with smtplib.SMTP(config["MAIL_SERVER"], config["MAIL_PORT"], timeout=10) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(config["MAIL_USERNAME"], config["MAIL_PASSWORD"])
        smtp.send_message(message)


def send_email(to, subject, body, link=None):
    app = current_app
    if app.testing:  # tests read the link from here instead of sending anything
        app.extensions.setdefault("outbox", []).append({"to": to, "subject": subject, "link": link})
    elif app.config.get("BREVO_API_KEY"):
        send_with_brevo_api(to, subject, body)
    elif app.config.get("MAIL_SERVER"):
        send_with_smtp(to, subject, body)
    else:
        # No email service set up: show the message in the terminal (local testing).
        print(f"\n--- EMAIL (not sent: no mail settings) ---\nTo: {to}\n{body}\n---\n", flush=True)
