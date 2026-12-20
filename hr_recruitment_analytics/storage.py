"""JSON persistence with atomic writes, plus an in-memory store."""
from __future__ import annotations

import json
import os
import tempfile
from copy import deepcopy
from pathlib import Path

from .errors import StorageError

COLLECTIONS = ["jobs", "candidates", "applications", "interviews", "scorecards", "offers"]


def empty_data() -> dict:
    data = {name: {} for name in COLLECTIONS}
    data["notes"] = []
    data["outbox"] = []
    data["meta"] = {"version": 1}
    return data


class Store:
    """Holds all collections as plain dicts; services mutate it in place."""

    def __init__(self, data: dict | None = None, path: str | Path | None = None):
        self.data = data if data is not None else empty_data()
        for name in COLLECTIONS:
            self.data.setdefault(name, {})
        self.data.setdefault("notes", [])
        self.data.setdefault("outbox", [])
        self.data.setdefault("meta", {"version": 1})
        self.path = Path(path) if path else None

    def collection(self, name: str) -> dict:
        return self.data[name]

    def counts(self) -> dict:
        return {name: len(self.data[name]) for name in COLLECTIONS}

    def snapshot(self) -> dict:
        return deepcopy(self.data)

    def save(self, path: str | Path | None = None) -> Path:
        target = Path(path or self.path or "")
        if str(target) in ("", "."):
            raise StorageError("no storage path configured")
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=str(target.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(self.data, handle, indent=2, sort_keys=True)
                handle.write("\n")
            os.replace(tmp, target)
        except OSError as exc:
            raise StorageError(str(exc)) from exc
        self.path = target
        return target

    @classmethod
    def load(cls, path: str | Path) -> "Store":
        target = Path(path)
        if not target.exists():
            return cls(path=target)
        try:
            data = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise StorageError(f"cannot read {target}: {exc}") from exc
        if not isinstance(data, dict):
            raise StorageError("storage file must contain a JSON object")
        return cls(data=data, path=target)
