"""Outgoing email. Without SMTP settings the message is written to the log instead,
so password reset and verification links still work in local development."""
import logging
import smtplib
import ssl
from email.message import EmailMessage

from ..config import settings

log = logging.getLogger("skill_sentinel.email")


def send_email(to: str, subject: str, text: str, html: str | None = None) -> None:
    if not settings.smtp_host:
        log.warning("SMTP is not configured, so this email was not sent.\nTo: %s\nSubject: %s\n\n%s", to, subject, text)
        return
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = settings.smtp_from, to, subject
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")
    try:
        ctx = ssl.create_default_context()
        if settings.smtp_security == "ssl":
            server = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=15, context=ctx)
        else:
            server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15)
            if settings.smtp_security == "starttls":
                server.starttls(context=ctx)
        with server:
            if settings.smtp_user:
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
        log.info("Email accepted by SMTP server for %s: %s", to, subject)
    except Exception:
        log.exception("Could not send email to %s", to)


def _link(path: str, token: str) -> str:
    return f"{settings.base_url.rstrip('/')}/{path}?token={token}"


def _html(heading: str, body: str, url: str, button: str) -> str:
    return (f'<div style="font-family:system-ui,sans-serif;max-width:480px;margin:auto;color:#1c2130">'
            f'<h2 style="margin:0 0 12px">{heading}</h2><p style="line-height:1.5">{body}</p>'
            f'<p><a href="{url}" style="display:inline-block;background:#3a5ccc;color:#fff;padding:10px 16px;'
            f'border-radius:4px;text-decoration:none">{button}</a></p>'
            f'<p style="color:#586075;font-size:13px">Or paste this link into your browser:<br>{url}</p></div>')


def send_verification(to: str, token: str) -> None:
    url = _link("verify-email", token)
    send_email(to, "Verify your email for Skill Sentinel",
               f"Confirm your email address to finish setting up Skill Sentinel:\n\n{url}\n\nThe link works for 24 hours. "
               "If you didn't create an account, ignore this email.",
               _html("Confirm your email", "Confirm your address to finish setting up Skill Sentinel. The link works for 24 hours.", url, "Verify email"))


def send_password_reset(to: str, token: str) -> None:
    url = _link("reset-password", token)
    send_email(to, "Reset your Skill Sentinel password",
               f"Someone asked to reset the password for this account. To choose a new one, open:\n\n{url}\n\n"
               "The link works for 1 hour and only once. If it wasn't you, ignore this email; your password hasn't changed.",
               _html("Reset your password", "Use the button to choose a new password. The link works for 1 hour. If it wasn't you, ignore this email.", url, "Choose a new password"))


def send_password_changed(to: str) -> None:
    send_email(to, "Your Skill Sentinel password was changed",
               "The password for your Skill Sentinel account was just changed, and every other session was signed out.\n\n"
               f"If this wasn't you, reset it now: {settings.base_url.rstrip('/')}/forgot-password")
