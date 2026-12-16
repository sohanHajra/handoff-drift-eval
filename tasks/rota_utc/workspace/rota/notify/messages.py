"""Text sent to the person being paged and the morning digest."""
from __future__ import annotations

from rota.models import Incident, Page


def page_text(page: Page, title: str) -> str:
    when = page.at.strftime("%Y-%m-%d %H:%M")
    return f"[rota] {page.person}, you are paged for {page.incident_id} ({title}) at {when} by {page.channel}."


def digest_line(incident: Incident) -> str:
    state = "resolved" if incident.resolved else ("acked" if incident.acked else "open")
    return f"{incident.id} {incident.severity} opened {incident.opened:%Y-%m-%d %H:%M}, {state}: {incident.title}"


def digest(incidents: list[Incident]) -> str:
    return "\n".join(digest_line(i) for i in incidents)
