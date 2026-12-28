"""Keep at most one practice day running, including after a browser reload.

Discover current lab namespaces rather than storing completion/history records.
Cleanup must finish successfully before another day can be started.
"""
from __future__ import annotations

import atexit
import json
import os
from pathlib import Path
import subprocess
import sys

from chapters import is_chapter
from safety import MAX_DAY, snapshot

ROOT = Path(__file__).resolve().parents[1]


def other_days(keep_day: int, namespaces: set[str]) -> list[int]:
    if not 1 <= keep_day <= MAX_DAY:
        raise ValueError('Invalid day')
    active = []
    for day in range(1, MAX_DAY + 1):
        names = {f'cka-d{day:02d}', f'cka-d{day:02d}-workshop'}
        if day == 18:
            names.add('cka-d18-frontend')
        if day != keep_day and names & namespaces:
            active.append(day)
    return active


def label(day: int) -> str:
    return f'Chapter {day - 20}' if is_chapter(day) else f'Day {day:02d}'


def end_other_days(keep_day: int, run=subprocess.run) -> None:
    if not 1 <= keep_day <= MAX_DAY:
        raise ValueError('Invalid day')
    result = run(['kubectl', 'get', 'namespaces', '-o', 'json'],
                 check=True, capture_output=True, text=True, timeout=30)
    namespaces = {item['metadata']['name'] for item in json.loads(result.stdout)['items']}
    # A learner may create files before pressing Start Lab, so namespaces alone
    # do not describe every active session.
    for day in range(1, MAX_DAY + 1):
        files = ROOT / 'answers' / f'day{day:02d}'
        if files.is_dir() and not files.is_symlink():
            namespaces.add(f'cka-d{day:02d}')
    for day in other_days(keep_day, namespaces):
        print(f'Ending {label(day)} before opening {label(keep_day)}...', flush=True)
        run(['bash', str(ROOT / 'days' / f'day{day:02d}' / 'cleanup.sh')], check=True)
    print(f'{label(keep_day)} selected. Other lab workloads have been removed.', flush=True)


def main() -> None:
    if len(sys.argv) != 2 or not sys.argv[1].isdigit() or not 1 <= int(sys.argv[1]) <= MAX_DAY:
        sys.exit(f'Usage: day_session.py <1..{MAX_DAY}>')
    day = int(sys.argv[1])
    config = snapshot(day)
    os.environ['KUBECONFIG'] = config
    atexit.register(lambda: Path(config).unlink(missing_ok=True))
    end_other_days(day)


if __name__ == '__main__':
    main()
