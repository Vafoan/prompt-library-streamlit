"""Optional SMTP email digest."""

from __future__ import annotations

import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from . import DISCLAIMER
from .config import Settings
from .models import IntelItem


def build_digest_html(items: list[IntelItem], tz_name: str) -> str:
    rows = []
    for item in items:
        rows.append(f"""
        <tr>
          <td>{item.badge} {item.category}</td>
          <td><b>{item.signal_score:.0f}</b></td>
          <td><a href="{item.url}">{item.title}</a><br>
              <small>{item.source} · {item.author} · {item.local_time(tz_name)}
              · sentiment: {item.sentiment}</small><br>
              {item.snippet(260)}</td>
        </tr>""")
    return f"""
    <html><body>
      <h2>Severe Asthma Biologics — Daily Intelligence Digest</h2>
      <p>{datetime.now().strftime('%A, %B %d %Y')}</p>
      <table border="0" cellpadding="6" style="border-collapse:collapse">
        <tr><th>Category</th><th>Signal</th><th>Item</th></tr>
        {''.join(rows) or '<tr><td colspan="3">No items in the past 24h.</td></tr>'}
      </table>
      <p><i>{DISCLAIMER}</i></p>
    </body></html>"""


def send_digest(settings: Settings, items: list[IntelItem]) -> bool:
    """Send the digest via SMTP. Returns False if SMTP isn't configured."""
    if not (settings.smtp_host and settings.smtp_from and settings.smtp_to):
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = (
        f"Asthma Biologics Intel Digest — {datetime.now():%Y-%m-%d} "
        f"({len(items)} items)"
    )
    msg["From"] = settings.smtp_from
    msg["To"] = settings.smtp_to
    msg.attach(
        MIMEText(build_digest_html(items, settings.user_timezone), "html")
    )

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as smtp:
        smtp.ehlo()
        try:
            smtp.starttls()
            smtp.ehlo()
        except smtplib.SMTPNotSupportedError:
            pass
        if settings.smtp_user and settings.smtp_password:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.sendmail(
            settings.smtp_from, settings.smtp_to.split(","), msg.as_string()
        )
    return True
