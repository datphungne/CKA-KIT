"""Chapters are lab units with their own checks, knowledge and catalog entry."""
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import safety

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


KNOWN_CHECKS = {"resource", "ready", "field", "missing_field", "exec", "logs", "file", "auth", "spread",
                "condition", "route_conditions", "service_http", "dns_query", "claim_provisioning", "operator_child",
                "blocked", "node_file", "min", "argv"}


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


@pytest.mark.skipif(not shutil.which('node'), reason='node not installed')
def test_chapter_exercises_stay_in_the_chapter_namespace():
    """Days switch to -workshop from question 6; chapters never do."""
    source = (ROOT / 'web/static/app.js').read_text(encoding='utf-8')
    helpers = [l for l in source.splitlines() if l.startswith(('function usesWorkshop(', 'function ns('))]
    script = ('const state={day:21},workspace={questions:{21:8,1:8}};const isChapter=d=>d===21;\n'
              + '\n'.join(helpers) + '\nconsole.log(ns());state.day=1;console.log(ns());')
    out = subprocess.run(['node', '-e', script], capture_output=True, text=True)
    assert out.stdout.split() == ['cka-d21', 'cka-d01-workshop'], out.stderr
    assert source.count('>=5') == 1, 'the workshop rule must live only in usesWorkshop'


def file_checks(number, files, tmp_path):
    """Grade only the file checks of exercise 21.<number> against the given answer files."""
    for name, text in files.items():
        (tmp_path / name).write_text(text, encoding='utf-8')
    task = load_chapter(21)['tasks'][number - 1]
    only = {'checks': [c for c in task['checks'] if c['type'] == 'file']}
    return check_task(only, 'cka-d21', lambda *a: (False, ''), tmp_path)


def test_node_list_needs_every_node_name(tmp_path):
    system = ' '.join(f'pod/{n}-cka-14d-control-plane' for n in
                      ('etcd', 'kube-apiserver', 'kube-scheduler', 'kube-controller-manager'))
    missing = 'node/cka-14d-control-plane\nnode/cka-14d-worker2\n'
    assert file_checks(1, {'21-01-nodes.txt': missing, '21-01-system.txt': system}, tmp_path)
    full = missing + 'node/cka-14d-worker\n'
    assert not file_checks(1, {'21-01-nodes.txt': full, '21-01-system.txt': system}, tmp_path)


def test_manifest_must_describe_the_greeter_pod(tmp_path):
    assert file_checks(4, {'21-04-pod.yaml': 'kind: Pod\n'}, tmp_path)


def test_answers_without_a_selector_fail(tmp_path):
    every_image = 'nginx:1.27 redis:7 busybox:1.36 httpd:2.4'
    assert file_checks(6, {'21-06-images.txt': every_image}, tmp_path)
    assert file_checks(11, {'21-11-backend.txt': 'pod/api\npod/db-backend\npod/mystery\n'}, tmp_path)
    assert not file_checks(11, {'21-11-backend.txt': 'pod/api\npod/db-backend\n'}, tmp_path)


def test_labelling_beyond_prod_fails():
    checks = load_chapter(21)['tasks'][4]['checks']
    unlabelled = {c['name'] for c in checks if c['type'] == 'missing_field'}
    assert unlabelled == {'inv-b', 'mystery', 'vault', 'db-backend'}


def test_day_limit_follows_the_catalog():
    assert safety.MAX_DAY == max(d['day'] for d in load_catalog()['days'])


def test_node_file_check_reads_from_a_lab_node():
    calls = []
    task = {'checks': [{'type': 'node_file', 'node': 'cka-14d-control-plane', 'path': '/opt/x.db'}]}
    assert not check_task(task, 'cka-d28', lambda *a: calls.append(a) or (True, ''))
    assert calls == [('docker', 'exec', 'cka-14d-control-plane', 'test', '-s', '/opt/x.db')]
    with pytest.raises(ValueError):
        check_task({'checks': [{'type': 'node_file', 'node': 'other', 'path': '/x'}]}, 'n', lambda *a: (True, ''))


def test_builder_writes_a_loadable_chapter(tmp_path):
    builder = load_builder()
    (tmp_path / 'web/static').mkdir(parents=True)
    (tmp_path / 'web/static/curriculum.json').write_text('{"days": [], "totalExercises": 0, "bootcampDays": 14}')
    chapter = builder.Chapter(2, 'T')
    chapter.lesson('A', 5, 'do', 'done', 'kubectl get pods', 'hint', [('d', 'https://kubernetes.io/docs/')],
                   'echo hi', [builder.ready('Pod', 'a')], '## x')
    chapter.seed({'apiVersion': 'v1', 'kind': 'Pod', 'metadata': {'name': 'seeded'}})
    chapter.write(tmp_path)
    day = tmp_path / 'days/day22'
    assert json.loads((day / 'checks.json').read_text(encoding='utf-8'))['tasks'][0]['id'] == '22.1'
    assert '## Exercise 22.1 — A (5 min)' in (day / 'TASKS.md').read_text(encoding='utf-8')
    assert (day / 'knowledge/22.1.md').is_file() and 'reset_day 22' in (day / 'setup.sh').read_text()
    assert b'\r' not in (day / 'setup.sh').read_bytes()
    catalog = json.loads((tmp_path / 'web/static/curriculum.json').read_text(encoding='utf-8'))
    assert catalog['days'][0] == {'day': 22, 'kind': 'chapter', 'chapter': 2, 'title': 'T', 'exerciseCount': 1, 'manualCount': 0}
    assert catalog['totalExercises'] == 1


def load_builder():
    spec = importlib.util.spec_from_file_location('chapter_builder', ROOT / 'materials/chapters/builder.py')
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    return builder


def test_min_check_needs_at_least_the_value():
    task = {'checks': [{'type': 'min', 'kind': 'Pod', 'name': 'p', 'path': ['status', 'restarts'], 'value': 1}]}
    for restarts, passes in ((0, False), (1, True), (4, True), (None, False)):
        body = json.dumps({'status': {} if restarts is None else {'restarts': restarts}})
        assert (not check_task(task, 'n', lambda *a: (True, body))) is passes, restarts


def test_check_may_look_in_a_companion_namespace():
    seen = []
    def run(*args):
        seen.append(args[2])
        return False, ''
    check_task({'checks': [{'type': 'field', 'kind': 'Pod', 'name': 'p', 'path': ['a'], 'equals': 1, 'namespace': 'cka-d24-quota'}]}, 'cka-d24', run)
    assert seen == ['cka-d24-quota']
    with pytest.raises(ValueError):
        check_task({'checks': [{'type': 'ready', 'kind': 'Pod', 'name': 'p', 'namespace': 'kube-system'}]}, 'cka-d24', run)


def test_auth_check_can_ask_about_a_user():
    seen = []
    def run(*args):
        seen.append(args)
        return True, 'yes'
    assert not check_task({'checks': [{'type': 'auth', 'user': 'dev', 'verb': 'list', 'resource': 'pods', 'allowed': True}]}, 'cka-d27', run)
    assert seen[0][-2:] == ('--as', 'dev')


def test_chapter_nine_workspace_ships_its_charts():
    from session_files import STARTER_ASSETS
    assert STARTER_ASSETS[29] == ('charts/mini-web', 'charts/training-operator', 'materials/kustomize/base')


def test_log_lines_must_be_separate():
    check = {'checks': [{'type': 'logs', 'kind': 'pod', 'name': 'counter', 'lines': ['count-1', 'count-2']}]}
    assert check_task(check, 'cka-d21', lambda *a: (True, 'count-1 count-2\n'))
    assert not check_task(check, 'cka-d21', lambda *a: (True, 'count-1\ncount-2\n'))


def test_argv_check_joins_command_and_args():
    check = {'checks': [{'type': 'argv', 'name': 'worker', 'equals': ['sleep', '3600']}]}
    def run(container):
        return lambda *a: (True, json.dumps({'spec': {'containers': [container]}}))
    assert not check_task(check, 'cka-d21', run({'command': ['sleep', '3600']}))
    assert not check_task(check, 'cka-d21', run({'command': ['sleep'], 'args': ['3600']}))
    assert not check_task(check, 'cka-d21', run({'args': ['sleep', '3600']}))
    assert check_task(check, 'cka-d21', run({'command': ['sleep 3600']}))


def test_damaged_progress_file_is_kept_aside(tmp_path):
    import progress
    path = tmp_path / 'progress.json'
    path.write_text('{broken', encoding='utf-8')
    progress.record('  [PASS]   21.1 Map', 21, path)
    assert (tmp_path / 'progress.json.bad').read_text(encoding='utf-8') == '{broken'
    assert '21.1' in progress.load(path)


def test_diagrams_come_from_the_official_docs():
    """No hand-drawn arrow art; every picture is a local copy with its source and licence."""
    static = Path(__file__).resolve().parents[1] / 'web' / 'static'
    pictures = 0
    for day in chapter_days():
        for path in sorted((static.parents[1] / 'days' / f'day{day:02d}' / 'knowledge').glob('*.md')):
            text = path.read_text(encoding='utf-8')
            for block in re.findall(r'```text\n(.*?)```', text, re.S):
                assert not re.search('->|<-|-->|⊂', block), f'{path.name}: drawn diagram\n{block}'
            for match in re.finditer(r'!\[[^\]]+\]\(([^)]+)\)\n\n([^\n]+)', text):
                source, caption = match.groups()
                assert source.startswith('/static/diagrams/'), path.name
                assert (static / source.removeprefix('/static/')).is_file(), source
                assert 'https://kubernetes.io/docs/' in caption and 'CC BY 4.0' in caption, path.name
                pictures += 1
            assert text.count('![') == len(re.findall(r'!\[[^\]]+\]\([^)]+\)\n\nHình|!\[[^\]]+\]\([^)]+\)\n\n\*Hình', text)), path.name
    assert pictures >= 15


def test_argv_check_accepts_the_same_command_through_a_shell():
    check = {'checks': [{'type': 'argv', 'name': 'worker', 'equals': ['sleep', '3600']}]}

    def run(container):
        return lambda *a: (True, json.dumps({'spec': {'containers': [container]}}))

    for container in ({'command': ['sh', '-c', 'sleep 3600']},
                      {'command': ['/bin/sh', '-c'], 'args': ['sleep 3600']},
                      {'command': ['bash'], 'args': ['-c', 'exec sleep 3600']}):
        assert not check_task(check, 'cka-d21', run(container)), container
    for script in ('echo config missing; exit 1', 'sleep 3600; exit 1', 'sleep 36', "sleep '3600"):
        assert check_task(check, 'cka-d21', run({'command': ['sh', '-c', script]})), script
