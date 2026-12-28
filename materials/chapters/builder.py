"""Turns a chapter definition (materials/chapters/chNN.py) into days/dayNN.

Run one chapter from the repository root: python materials/chapters/ch02.py
"""
import json
import sys
from pathlib import Path

import yaml
sys.path.insert(0, str(Path(__file__).resolve().parent))
from figures import place

ROOT = Path(__file__).resolve().parents[2]
DOCS = 'https://kubernetes.io/docs/'


def has(name, *contains, words=(), excludes=()):
    check = {'type': 'file', 'name': name}
    for key, value in (('contains', contains), ('words', words), ('excludes', excludes)):
        if value:
            check[key] = list(value)
    return check


def resource(kind, name, expected):
    return {'type': 'resource', 'kind': kind, 'name': name, 'expected': expected}


def ready(kind, name):
    return {'type': 'ready', 'kind': kind, 'name': name}


def field(kind, name, path, equals):
    return {'type': 'field', 'kind': kind, 'name': name, 'path': path, 'equals': equals}


def missing(kind, name, path):
    return {'type': 'missing_field', 'kind': kind, 'name': name, 'path': path}


def execs(pod, args, **expect):
    return {'type': 'exec', 'pod': pod, 'args': args, **expect}


def logs(kind, name, *contains):
    return {'type': 'logs', 'kind': kind, 'name': name, 'contains': list(contains)}


class Chapter:
    def __init__(self, number, title, setup_before='', setup_after=''):
        self.number, self.title, self.day = number, title, 20 + number
        self.setup_before, self.setup_after = setup_before, setup_after
        self.lessons, self.seeds = [], []

    def lesson(self, title, minutes, mission, passed, check, hint, docs, solution, checks, knowledge):
        self.lessons.append(dict(title=title, minutes=minutes, mission=mission, passed=passed, check=check, hint=hint,
                                 docs=[{'title': t, 'url': u} for t, u in docs], solution=solution.strip() + '\n',
                                 checks=checks, knowledge=place(f'{20 + self.number}.{len(self.lessons) + 1}', knowledge.strip() + '\n')))

    def seed(self, *manifests):
        """Objects (dicts or YAML text) that exist before the learner starts."""
        self.seeds.extend(m if isinstance(m, str) else yaml.safe_dump(m, sort_keys=False) for m in manifests)

    def _setup(self):
        text = ('#!/usr/bin/env bash\nset -euo pipefail\nROOT="$(cd "$(dirname "$0")/../.." && pwd)"\n'
                f'source "$ROOT/lib/common.sh"\nreset_day {self.day}\n')
        if self.setup_before:
            text += self.setup_before.strip() + '\n'
        if self.seeds:
            text += 'kubectl -n "$NS" apply -f - <<\'MANIFEST\'\n' + '---\n'.join(s.strip() + '\n' for s in self.seeds) + 'MANIFEST\n'
        if self.setup_after:
            text += self.setup_after.strip() + '\n'
        return text + f'echo "Chapter {self.number} ready."\n'

    def write(self, root=ROOT):
        root, day = Path(root), self.day
        folder = root / 'days' / f'day{day}'
        (folder / 'knowledge').mkdir(parents=True, exist_ok=True)

        def put(path, text):
            path.write_bytes(text.encode('utf-8'))  # LF only: these run inside Linux.

        tasks = (f'# Chapter {self.number} — {self.title}\n\n**Workspace:** All task artifacts go to `answers/`. '
                 f'All Kubernetes resources go to namespace `cka-d{day}` unless the task says otherwise.\n')
        hints, checks = {}, []
        for index, item in enumerate(self.lessons, 1):
            key = f'{day}.{index}'
            tasks += (f"\n## Exercise {key} — {item['title']} ({item['minutes']} min)\n\n"
                      f"**Your mission:** {item['mission']}\n\n**Pass when:** {item['passed']}\n\n")
            if item['check']:
                tasks += f"**Check yourself:**\n\n```bash\n{item['check']}\n```\n"
            hints[key] = {'docs': item['docs'], 'hint': item['hint'], 'automated': True, 'solution': item['solution']}
            checks.append({'id': key, 'title': item['title'], 'checks': item['checks']})
            put(folder / 'knowledge' / f'{key}.md', item['knowledge'])
        put(folder / 'TASKS.md', tasks)
        put(folder / 'HINTS.yaml', yaml.safe_dump({'exercises': hints}, sort_keys=False, allow_unicode=True, width=100))
        put(folder / 'checks.json', json.dumps({'namespace': f'cka-d{day}', 'tasks': checks}, indent=2) + '\n')
        head = ('#!/usr/bin/env bash\nset -euo pipefail\nROOT="$(cd "$(dirname "$0")/../.." && pwd)"\n'
                'source "$ROOT/lib/common.sh"\n')
        put(folder / 'setup.sh', self._setup())
        put(folder / 'verify.sh', head + f'require_lab_cluster\npython3 "$ROOT/bin/grade.py" {day}\n')
        put(folder / 'cleanup.sh', head + f'cleanup_day {day}\n')

        catalog = root / 'web/static/curriculum.json'
        data = json.loads(catalog.read_text(encoding='utf-8'))
        entry = {'day': day, 'kind': 'chapter', 'chapter': self.number, 'title': self.title,
                 'exerciseCount': len(self.lessons), 'manualCount': 0}
        data['days'] = sorted([d for d in data['days'] if d['day'] != day] + [entry], key=lambda d: d['day'])
        data['totalExercises'] = sum(d['exerciseCount'] for d in data['days'])
        put(catalog, json.dumps(data, indent=2, ensure_ascii=False) + '\n')
        print(f'Chapter {self.number}: {len(self.lessons)} exercises written to {folder}')
