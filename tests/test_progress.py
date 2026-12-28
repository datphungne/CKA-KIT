"""Passed exercises survive reloads and End lab; only the server writes them."""
import sys

import pytest
from fastapi.testclient import TestClient

import app as console
import progress
import session_files
import workshops

OUTPUT = '''CKA Practice Day 21
  [PASS]   21.1 Map the cluster
  [FAIL]   21.2 Investigate a Pod
    [DETAIL] [PASS] 21.9 not a result line
  [PASS]   01.1 Other day
'''


def test_records_only_pass(tmp_path):
    path = tmp_path / 'progress.json'
    progress.record(OUTPUT, 21, path)
    assert set(progress.load(path)) == {'21.1'}


def test_later_fail_keeps_first_pass(tmp_path):
    path = tmp_path / 'progress.json'
    progress.record(OUTPUT, 21, path)
    first = progress.load(path)['21.1']
    progress.record('  [FAIL]   21.1 x\n', 21, path)
    progress.record(OUTPUT, 21, path)
    assert progress.load(path) == {'21.1': first}


@pytest.mark.parametrize('content', ['{oops', '', '[]', '{"passed": 3}'])
def test_corrupt_file_is_empty(tmp_path, content):
    path = tmp_path / 'progress.json'
    path.write_text(content, encoding='utf-8')
    assert progress.load(path) == {}
    progress.record(OUTPUT, 21, path)
    assert set(progress.load(path)) == {'21.1'}


def test_survives_clear_answers(tmp_path, monkeypatch):
    for module in (workshops, session_files):
        monkeypatch.setattr(module, 'ROOT', tmp_path)
    work = tmp_path / 'answers' / 'day21' / 'answers'
    work.mkdir(parents=True)
    path = tmp_path / 'answers' / 'progress.json'
    progress.record(OUTPUT, 21, path)
    workshops.clear_answers(21)
    assert not work.exists() and set(progress.load(path)) == {'21.1'}


def test_finished_verify_job_records_even_when_some_fail(tmp_path, monkeypatch):
    monkeypatch.setattr(progress, 'PATH', tmp_path / 'progress.json')
    script = "import sys; print('  [PASS]   21.1 x'); sys.exit(1)"
    job = {'action': 'verify', 'day': 21, 'output': '', 'state': 'running'}
    console._busy.acquire()
    console.launch_job(job, [sys.executable, '-c', script])
    assert job['code'] == 1 and set(progress.load(progress.PATH)) == {'21.1'}


def test_read_only_api(tmp_path, monkeypatch):
    monkeypatch.setattr(progress, 'PATH', tmp_path / 'progress.json')
    client = TestClient(console.app, base_url='http://127.0.0.1:8765', client=('172.20.0.1', 50000))
    assert client.get('/api/progress').json() == {'passed': {}}
    response = client.post('/api/progress', json={}, headers={'Origin': 'http://127.0.0.1:8765'})
    assert response.status_code == 405
