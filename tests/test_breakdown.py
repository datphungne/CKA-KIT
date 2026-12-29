"""Check lab reports every requirement of an exercise, not only the verdict."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from workshops import check_task

ROOT = Path(__file__).resolve().parents[1]
API = {'checks': [
    {'type': 'resource', 'kind': 'Pod', 'name': 'api', 'expected': {
        'metadata': {'labels': {'tier': 'backend'}},
        'spec': {'containers': [{'image': 'httpd:2.4', 'env': [{'name': 'MODE', 'value': 'live'}]}]}}},
    {'type': 'ready', 'kind': 'Pod', 'name': 'api'},
]}


def report(task, pod, tmp_path):
    rows = []
    run = lambda *a: (bool(pod), json.dumps(pod) if pod else '')
    check_task(task, 'cka-d21', run, tmp_path, report=rows)
    return rows


def test_each_requirement_of_a_resource_is_reported_separately(tmp_path):
    pod = {'kind': 'Pod', 'metadata': {'labels': {'tier': 'backend'}},
           'spec': {'containers': [{'image': 'nginx:1.27', 'env': [{'name': 'MODE', 'value': 'live'}]}]},
           'status': {'phase': 'Running', 'containerStatuses': [{'ready': True}]}}
    assert report(API, pod, tmp_path) == [
        (True, 'Pod api: exists'), (True, 'Pod api: label tier'), (False, 'Pod api: image — now nginx:1.27'),
        (True, 'Pod api: env MODE'), (True, 'Pod api: Ready')]


def test_a_missing_object_is_one_line(tmp_path):
    assert report(API, None, tmp_path) == [(False, 'Pod api: exists — not created')]


def test_answer_files_are_reported_without_giving_the_answer(tmp_path):
    task = {'checks': [{'type': 'file', 'name': 'image.txt', 'contains': ['httpd:2.4']}]}
    assert report(task, None, tmp_path) == [(False, 'answers/image.txt: exists — file not created')]
    (tmp_path / 'image.txt').write_text('nginx')
    assert report(task, None, tmp_path) == [(True, 'answers/image.txt: exists'), (False, 'answers/image.txt: content — not what the task asks for')]


@pytest.mark.skipif(not shutil.which('node'), reason='node not installed')
def test_the_console_groups_requirements_under_their_exercise():
    source = (ROOT / 'web/static/app.js').read_text(encoding='utf-8')
    parser = [l for l in source.splitlines() if l.startswith('function parseGrading(')]
    output = ('    [OK] a\n    [MISS] b\n  [FAIL]   21.11 Challenge\n    [OK] c\n  [PASS]   21.1 Map\n'
              'Summary: 1 passed\n')
    script = parser[0] + f'\nconsole.log(JSON.stringify(parseGrading({json.dumps(output)},21)));'
    out = subprocess.run(['node', '-e', script], capture_output=True, text=True)
    assert json.loads(out.stdout) == {
        'results': {'11': 'FAIL', '1': 'PASS'},
        'details': {'11': [{'ok': True, 'label': 'a'}, {'ok': False, 'label': 'b'}], '1': [{'ok': True, 'label': 'c'}]}}, out.stderr


def test_a_miss_says_what_the_cluster_shows_instead(tmp_path):
    pod = {'kind': 'Pod', 'metadata': {},
           'spec': {'containers': [{'image': 'httpd:2.4', 'env': [{'name': 'Mode', 'value': 'live'}]}]},
           'status': {'phase': 'Pending', 'containerStatuses': [
               {'ready': False, 'state': {'waiting': {'reason': 'ImagePullBackOff'}}}]}}
    missed = [label for passed, label in report(API, pod, tmp_path) if not passed]
    assert missed == ['Pod api: label tier — not set',
                      'Pod api: env MODE — not set (found: Mode)',
                      'Pod api: Ready — ImagePullBackOff']
