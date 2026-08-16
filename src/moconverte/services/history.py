"""Small, local-only persistence for recent jobs and user preferences."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from moconverte.models import JobResult


@dataclass(frozen=True, slots=True)
class HistoryEntry:
    """Metadata about a successful job; no document contents are retained."""

    source_path: Path
    output_path: Path
    timestamp: str
    original_size: int
    output_size: int

    @property
    def source_name(self) -> str:
        return self.source_path.name

    @property
    def output_name(self) -> str:
        return self.output_path.name

    @property
    def saved_bytes(self) -> int:
        return self.original_size - self.output_size


class HistoryStore:
    """Persist recent successful jobs in an atomic JSON file on the local disk."""

    _MAX_ENTRIES = 50

    def __init__(self, path: Path | None = None) -> None:
        if path is None:
            local_app_data = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
            path = local_app_data / "MoConverteAqui" / "settings.json"
        self.path = Path(path)

    def record(self, result: JobResult) -> None:
        if not result.success or result.output_path is None:
            return
        if result.original_size is None or result.output_size is None:
            return
        data = self._load()
        entry = {
            "source_name": result.source_path.name,
            "source_path": str(result.source_path),
            "output_name": result.output_path.name,
            "output_path": str(result.output_path),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "original_size": result.original_size,
            "output_size": result.output_size,
        }
        entries = [entry, *data.get("history", [])]
        data["history"] = entries[: self._MAX_ENTRIES]
        self._save(data)

    def recent(self, limit: int = 20) -> list[HistoryEntry]:
        if limit <= 0:
            return []
        return [self._entry(raw) for raw in self._load().get("history", [])[:limit]]

    def save_output_directory(self, path: Path) -> None:
        data = self._load()
        data["output_directory"] = str(path)
        self._save(data)

    def output_directory(self) -> Path | None:
        value = self._load().get("output_directory")
        return Path(value) if value else None

    def _load(self) -> dict[str, Any]:
        try:
            with self.path.open("r", encoding="utf-8") as stream:
                data = json.load(stream)
            return data if isinstance(data, dict) else {}
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return {}

    def _save(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(self.path.name + ".tmp")
        temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self.path)

    @staticmethod
    def _entry(raw: dict[str, Any]) -> HistoryEntry:
        return HistoryEntry(
            source_path=Path(raw["source_path"]),
            output_path=Path(raw["output_path"]),
            timestamp=str(raw["timestamp"]),
            original_size=int(raw["original_size"]),
            output_size=int(raw["output_size"]),
        )
