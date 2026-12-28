"""Which exercises have ever passed. Lives beside the day workspaces, never inside one."""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / 'answers' / 'progress.json'


def load(path: Path | None = None) -> dict[str, str]:
    """Exercise id -> first pass time. A missing or damaged file means no progress yet."""
    try:
        passed = json.loads((path or PATH).read_text(encoding='utf-8'))['passed']
        return dict(passed) if isinstance(passed, dict) else {}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def record(output: str, day: int, path: Path | None = None) -> None:
    path = path or PATH
    ids = re.findall(rf'^\s*\[PASS\]\s+({int(day):02d}\.\d+)\b', output, re.M)
    if not ids:
        return
    passed = load(path)
    if not passed and path.is_file():
        try:
            json.loads(path.read_text(encoding='utf-8'))['passed'].items()
        except (ValueError, KeyError, TypeError, AttributeError):
            os.replace(path, path.with_name(path.name + '.bad'))  # keep it for manual recovery
    now = datetime.now(timezone.utc).isoformat(timespec='seconds')
    for exercise in ids:
        passed.setdefault(exercise, now)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.tmp')
    temp.write_text(json.dumps({'version': 1, 'passed': passed}, indent=2) + '\n', encoding='utf-8')
    os.replace(temp, path)
