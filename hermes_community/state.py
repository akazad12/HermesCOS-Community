"""In-memory, single-owner demonstration. Adapters here never open real stores."""
import json
import secrets
import time
from copy import deepcopy
from datetime import datetime
from pathlib import Path


def read_fixture():
    return json.loads((Path(__file__).parent / "demo" / "fixtures.json").read_text(encoding="utf-8"))


def fields(body, *keys):
    if not isinstance(body, dict) or body.keys() != set(keys):
        raise ValueError("Unexpected fields")


def string(value, limit):
    if not isinstance(value, str) or not 0 < len(value.strip()) <= limit:
        raise ValueError("Enter a value within the displayed limit")
    return value.strip()


class Demo:
    def __init__(self, clock=time.monotonic):
        self.fixture = read_fixture()
        self.clock = clock
        self.clear()

    def clear(self):
        self.events = {row["id"]: deepcopy(row) for row in self.fixture["calendar"]}
        self.revision = 0
        self.pending = None
        self.memory = {}
        self.health = {}
        self.consent = False

    def propose(self, body):
        fields(body, "operation", "id", "title", "start", "end")
        operation = body["operation"]
        key = string(body["id"], 100) if operation != "create" else secrets.token_hex(12)
        before = self.events.get(key)
        if operation not in ("create", "edit", "cancel") or (operation != "create" and before is None):
            raise ValueError("Select a valid calendar operation and event")
        after = None
        if operation != "cancel":
            title = string(body["title"], 100)
            start, end = string(body["start"], 16), string(body["end"], 16)
            for value in (start, end):
                try:
                    timestamp = datetime.fromisoformat(value)
                except ValueError as error:
                    raise ValueError("Use local date and time") from error
                if timestamp.isoformat(timespec="minutes") != value:
                    raise ValueError("Use local date and time")
            if start >= end:
                raise ValueError("End must follow start")
            if before is None and len(self.events) >= 100:
                raise ValueError("Calendar demo limit reached")
            after = {"id": key, "title": title, "start": start, "end": end}
        result = {"approval": secrets.token_urlsafe(18), "before": before, "after": after}
        self.pending = (result, self.revision, self.clock() + 300)
        return deepcopy(result)

    def decide(self, body):
        fields(body, "approval", "approve")
        if type(body["approve"]) is not bool:
            raise ValueError("Choose Approve or Decline")
        if self.pending is None:
            raise ValueError("Proposal is no longer pending")
        item, version, expires = self.pending
        if item["approval"] != body["approval"]:
            raise ValueError("Proposal is no longer pending")
        self.pending = None
        if version != self.revision or self.clock() >= expires:
            raise ValueError("Proposal expired or calendar changed")
        if body["approve"]:
            if item["after"] is None:
                del self.events[item["before"]["id"]]
            else:
                self.events[item["after"]["id"]] = item["after"]
            self.revision += 1
        return {"applied": body["approve"]}

    def run(self, action, body):
        if action == "calendar/propose":
            return self.propose(body)
        if action == "calendar/decide":
            return self.decide(body)
        if action == "memory/add":
            fields(body, "text")
            text = string(body["text"], 500)
            if len(self.memory) >= 100:
                raise ValueError("Memory demo limit reached")
            key = secrets.token_hex(10)
            self.memory[key] = text
            return {"saved": True}
        if action == "memory/delete":
            fields(body, "id")
            return {"deleted": self.memory.pop(string(body["id"], 50), None) is not None}
        if action == "health/consent":
            fields(body, "allow")
            if type(body["allow"]) is not bool:
                raise ValueError("Choose whether to allow the synthetic adapter")
            self.consent = body["allow"]
            if not self.consent:
                self.health.clear()
            return {"allowed": self.consent}
        fields(body)
        if action == "health/import":
            if not self.consent:
                raise ValueError("Allow the synthetic adapter first")
            previous = len(self.health)
            for row in self.fixture["health"]["samples"]:
                self.health.setdefault((row["source"], row["id"]), deepcopy(row))
            return {"added": len(self.health) - previous}
        if action == "reset":
            self.clear()
            return {"reset": True}
        raise ValueError("Unknown operation")

    def view(self):
        return {
            "events": list(self.events.values()),
            "memory": self.memory,
            "health": list(self.health.values()),
            "consent": self.consent,
            "products": self.fixture["products"],
        }


def answer(demo, prompt):
    question = prompt.casefold()
    if question.startswith("find memory "):
        term = question.removeprefix("find memory ").strip()
        return "\n".join(text for text in demo.memory.values() if term and term in text.casefold()) or "No matching notes."
    if "calendar" in question:
        return "\n".join(f"{row['start']}  {row['title']}" for row in demo.events.values()) or "No demo events."
    if "beauty" in question or "barcode" in question:
        return "Use Beauty Center to scan a photo locally or enter a barcode. The catalog is synthetic."
    if "health" in question:
        return "The synthetic HealthBridge adapter is available in Health. It requires consent and imports fixture observations only."
    return "Try asking about the calendar, barcode scanning, or Health. Use 'find memory' followed by a word to search saved notes."
