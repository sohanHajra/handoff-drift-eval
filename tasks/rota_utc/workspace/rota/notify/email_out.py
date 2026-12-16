"""Email copy of a page, for people who asked for mail as well as SMS."""
from __future__ import annotations

import time
from email.message import EmailMessage
from email.utils import formatdate

from rota.models import Page
from rota.notify.messages import page_text

SENDER = "rota@lakeside.example"


def page_email(page: Page, to_addr: str, title: str) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = SENDER
    msg["To"] = to_addr
    msg["Subject"] = f"Page: {page.incident_id} {title}"
    msg["Date"] = formatdate(time.mktime(page.at.timetuple()), localtime=True)
    msg.set_content(page_text(page, title) + "\n")
    return msg
