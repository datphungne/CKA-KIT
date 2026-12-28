"""Read generated curriculum metadata shared by the console and grader."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def load_catalog():
    return json.loads((ROOT/'web/static/curriculum.json').read_text(encoding='utf-8'))


def day_spec(day):
    from safety import MAX_DAY
    if not 1<=int(day)<=MAX_DAY:
        raise ValueError('Invalid day')
    return next(item for item in load_catalog()['days'] if item['day']==int(day))


def exercise_count(day):
    return day_spec(day)['exerciseCount']
