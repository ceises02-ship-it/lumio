import smtplib
import ssl
from email.message import EmailMessage

from flask import current_app


def send_email(to, subject, body, link=None):
    app = current_app
    if app.testing:  # tests read the link from here instead of sending anything
        app.extensions.setdefault("outbox", []).append({"to": to, "link": link})
        return
    if not app.config.get("MAIL_SERVER"):
        # No email service set up: show the message in the terminal (local testing).
        print(f"\n--- EMAIL (not sent: MAIL_SERVER is not set) ---\nTo: {to}\n{body}\n---\n", flush=True)
        return
    message = EmailMessage()
    message["From"] = app.config["MAIL_SENDER"]
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    with smtplib.SMTP(app.config["MAIL_SERVER"], app.config["MAIL_PORT"], timeout=10) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(app.config["MAIL_USERNAME"], app.config["MAIL_PASSWORD"])
        smtp.send_message(message)
