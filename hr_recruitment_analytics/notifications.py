"""In-app notification outbox with message templates (no external sending)."""
from __future__ import annotations

from .utils import new_id, now_iso

TEMPLATES = {
    "application_received": "Hello {name}, we received your application for {job}.",
    "stage_changed": "Hello {name}, your application for {job} moved to {stage}.",
    "interview_scheduled": "Hello {name}, your interview for {job} is at {when}.",
    "offer_extended": "Hello {name}, we are pleased to extend an offer for {job}.",
    "rejection": "Hello {name}, thank you for applying for {job}; we will not move forward.",
}


def render_template(template: str, context: dict) -> str:
    text = TEMPLATES.get(template, template)
    for key, value in context.items():
        text = text.replace("{" + key + "}", str(value))
    return text


class Outbox:
    def __init__(self, store):
        self.store = store

    def enqueue(self, recipient: str, template: str, context: dict | None = None) -> dict:
        message = {"id": new_id("msg"), "recipient": recipient, "template": template,
                   "body": render_template(template, context or {}),
                   "status": "queued", "created_at": now_iso()}
        self.store.data["outbox"].append(message)
        return dict(message)

    def list(self, status: str | None = None) -> list[dict]:
        rows = self.store.data["outbox"]
        if status:
            rows = [r for r in rows if r["status"] == status]
        return [dict(r) for r in rows]

    def mark_sent(self, message_id: str) -> dict:
        for row in self.store.data["outbox"]:
            if row["id"] == message_id:
                row["status"] = "sent"
                row["sent_at"] = now_iso()
                return dict(row)
        from .errors import NotFoundError
        raise NotFoundError(f"message not found: {message_id}")

    def flush(self) -> int:
        count = 0
        for row in self.store.data["outbox"]:
            if row["status"] == "queued":
                row["status"] = "sent"
                row["sent_at"] = now_iso()
                count += 1
        return count
