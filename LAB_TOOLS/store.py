# -*- coding: utf-8 -*-
"""Small JSON/log helpers for the local OCR pilot. All runtime files are gitignored."""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import LOG, RUNTIME, SCHEMA_VERSION, ensure_dirs


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path, default: Any) -> Any:
    ensure_dirs()
    if not Path(path).exists():
        return default
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def save_json(path: Path, data: Any) -> None:
    ensure_dirs()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, indent=2)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(payload + "\n")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def default_state() -> dict[str, Any]:
    return {"schema": SCHEMA_VERSION, "runs": 0, "files": {}}


def default_pending() -> dict[str, Any]:
    return {"schema": SCHEMA_VERSION, "next_record": 1, "groups": []}


def log_line(message: str) -> None:
    ensure_dirs()
    with open(LOG, "a", encoding="utf-8", newline="\n") as fh:
        fh.write("%s %s\n" % (now_iso(), message))

