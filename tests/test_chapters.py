"""Chapters are lab units with their own checks, knowledge and catalog entry."""
import importlib.util
import json
import re
import sys
from pathlib import Path

from chapters import chapter_graders, is_chapter, load_chapter
from curriculum import exercise_count, load_catalog
from hints import load_hints
from workshops import check_task, load_workshop

ROOT = Path(__file__).resolve().parents[1]


def chapter_days():
    return [d['day'] for d in load_catalog()['days'] if d.get('kind') == 'chapter']


def test_chapter_is_registered():
    assert is_chapter(21) and not is_chapter(1)
    assert exercise_count(21) == len(load_chapter(21)['tasks'])


def test_chapter_ids_match_files():
    for day in chapter_days():
        markdown = (ROOT / 'days' / f'day{day}' / 'TASKS.md').read_text(encoding='utf-8')
        ids = [f'{day}.{i}' for i in range(1, exercise_count(day) + 1)]
        assert re.findall(r'^## Exercise (\d{2}\.\d+) ', markdown, re.M) == ids
        assert list(load_hints(day)) == ids
        assert [t['id'] for t in load_chapter(day)['tasks']] == ids


def test_chapter_has_empty_workshop():
    assert load_workshop(21)['tasks'] == []


def test_build_keeps_chapters(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / 'materials' / 'workshops'))
    spec = importlib.util.spec_from_file_location('workshop_build', ROOT / 'materials/workshops/build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    chapter = {'day': 21, 'kind': 'chapter', 'chapter': 1, 'title': 't', 'exerciseCount': 2, 'manualCount': 0}
    old = {'day': 1, 'title': 'old', 'exerciseCount': 9, 'manualCount': 0}
    fresh = {'day': 1, 'title': 'new', 'exerciseCount': 12, 'manualCount': 0}
    merged = build.merge_catalog([fresh], {'days': [old, chapter]})
    assert merged['days'] == [fresh, chapter]
    assert merged['totalExercises'] == 14 and merged['bootcampDays'] == 14


KNOWN_CHECKS = {'resource', 'ready', 'field', 'missing_field', 'exec', 'logs', 'file'}


def test_checks_are_known_types():
    for day in chapter_days():
        for task in load_chapter(day)['tasks']:
            assert task['checks'], task['id']
            assert {c['type'] for c in task['checks']} <= KNOWN_CHECKS, task['id']


def test_empty_cluster_fails_every_task(tmp_path):
    for day in chapter_days():
        data = load_chapter(day)
        for task in data['tasks']:
            assert check_task(task, data['namespace'], lambda *a: (False, ''), tmp_path), task['id']


def test_graders_follow_chapter_order():
    seen = []
    graders = chapter_graders(21, lambda task, ns, run: seen.append((task['id'], ns)) or True, run=None)
    assert [title for title, _ in graders] == [t['title'] for t in load_chapter(21)['tasks']]
    assert all(fn() for _, fn in graders)
    assert seen == [(t['id'], 'cka-d21') for t in load_chapter(21)['tasks']]


def test_chapter_one_follows_the_planned_path():
    titles = [t['title'] for t in load_chapter(21)['tasks']]
    assert titles[:5] == ['Map the cluster', 'Investigate a Pod', 'Run your first Pod',
                          'Write a Pod in YAML', 'Organise with labels']


def test_chapter_one_ends_with_a_challenge():
    titles = [t['title'] for t in load_chapter(21)['tasks']]
    assert titles[5:] == ['Extract data with JSONPath', 'Command and args', 'Look inside a running Pod',
                          'Fix an image pull error', 'Fix a crashing Pod', 'Chapter challenge']


def test_chapter_setup_seeds_every_referenced_pod():
    setup = (ROOT / 'days/day21/setup.sh').read_text(encoding='utf-8')
    seeded = re.findall(r'^  name: (\S+)$', setup, re.M)
    assert seeded == ['mystery', 'inv-a', 'inv-b', 'inv-c', 'vault', 'shop', 'worker', 'db-backend', 'broken-front']
