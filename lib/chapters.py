"""Chapters: lab units stored like days (days/dayNN) but graded from checks.json."""
import json
from pathlib import Path

from curriculum import day_spec

ROOT = Path(__file__).resolve().parents[1]


def is_chapter(day: int) -> bool:
    return day_spec(day).get('kind') == 'chapter'


def load_chapter(day: int) -> dict:
    spec = day_spec(day)
    data = json.loads((ROOT / 'days' / f'day{int(day):02d}' / 'checks.json').read_text(encoding='utf-8'))
    if data['namespace'] != f'cka-d{int(day):02d}':
        raise ValueError('Invalid chapter namespace')
    if [t['id'] for t in data['tasks']] != [f'{int(day):02d}.{i}' for i in range(1, spec['exerciseCount'] + 1)]:
        raise ValueError('Invalid chapter exercise IDs')
    return data
