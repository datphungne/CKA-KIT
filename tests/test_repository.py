"""Static checks: lab content, shell scripts, grader coverage and packaging."""
import ast
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from curriculum import exercise_count, load_catalog

ROOT = Path(__file__).resolve().parents[1]
DAYS = [ROOT / 'days' / f'day{d:02d}' for d in range(1, 1 + max(d['day'] for d in load_catalog()['days']))]
SCRIPTS = sorted(p for p in ROOT.rglob('*.sh') if '.git' not in p.parts)
BASH = shutil.which('bash')


@pytest.mark.parametrize('day', DAYS, ids=lambda p: p.name)
def test_day_folder_complete(day):
    for name in ('TASKS.md', 'setup.sh', 'verify.sh', 'cleanup.sh'):
        assert (day / name).is_file(), f'{day.name}/{name} missing'
    ids=re.findall(r'^## Exercise (\d{2}\.\d+) ', (day / 'TASKS.md').read_text(encoding='utf-8'), re.M)
    number=int(day.name[3:])
    assert ids==[f'{number:02d}.{i}' for i in range(1,exercise_count(number)+1)]


def test_grader_has_checks_for_all_exercises():
    tree = ast.parse((ROOT / 'bin' / 'grade.py').read_text(encoding='utf-8'))
    tasks = next(n.value for n in ast.walk(tree)
                 if isinstance(n, ast.AnnAssign) and getattr(n.target, 'id', '') == 'TASKS')
    counts = {k.value: len(v.elts) for k, v in zip(tasks.keys, tasks.values, strict=True)}
    from workshops import load_workshop
    for day in range(1,21):
        assert counts[day]+len(load_workshop(day)['tasks'])==exercise_count(day)


@pytest.mark.skipif(not BASH, reason='bash not installed')
@pytest.mark.parametrize('script', SCRIPTS, ids=lambda p: str(p.relative_to(ROOT)))
def test_shell_syntax(script):
    text = script.read_text(encoding='utf-8').replace('\r\n', '\n')
    result = subprocess.run([BASH, '-n'], input=text, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize('day', DAYS, ids=lambda p: p.name)
def test_day_scripts_go_through_safety_guard(day):
    """Every script that touches the cluster must source common.sh and use its guarded helpers."""
    setup = (day / 'setup.sh').read_text(encoding='utf-8')
    verify = (day / 'verify.sh').read_text(encoding='utf-8')
    cleanup = (day / 'cleanup.sh').read_text(encoding='utf-8')
    for text in (setup, verify, cleanup):
        assert 'source "$ROOT/lib/common.sh"' in text
    assert 'reset_day' in setup
    assert 'require_lab_cluster' in verify
    assert 'cleanup_day' in cleanup
    assert 'config use-context' not in setup + cleanup


@pytest.mark.skipif(not BASH, reason='bash not installed')
@pytest.mark.parametrize('value,expected', [('1', 'cka-d01'), ('07', 'cka-d07'), ('14', 'cka-d14'), ('20', 'cka-d20'), ('21', 'cka-d21')])
def test_ns_for_day_valid(value, expected):
    out = subprocess.run([BASH, '-c', f'source lib/common.sh; ns_for_day "{value}"'],
                         cwd=ROOT, capture_output=True, text=True)
    assert out.returncode == 0 and out.stdout == expected


@pytest.mark.skipif(not BASH, reason='bash not installed')
@pytest.mark.parametrize('value', ['0', '31', 'abc', '1; rm -rf /', '', 'kube-system'])
def test_ns_for_day_rejects_everything_else(value):
    out = subprocess.run([BASH, '-c', 'source lib/common.sh; ns_for_day "$1"', '_', value],
                         cwd=ROOT, capture_output=True, text=True)
    assert out.returncode != 0
    assert 'kube-system' not in out.stdout


def test_compose_binds_loopback_and_hides_host_kubeconfig():
    compose = yaml.safe_load((ROOT / 'compose.yaml').read_text(encoding='utf-8'))
    console = compose['services']['console']
    assert all(str(p).startswith('127.0.0.1:') for p in console['ports'])
    mounts = ' '.join(console['volumes'])
    assert '.kube' not in mounts and '~' not in mounts and '$HOME' not in mounts


def test_ui_has_no_external_runtime_dependencies():
    html = (ROOT / 'web' / 'static' / 'index.html').read_text(encoding='utf-8')
    assert not re.search(r'(src|href)="https?://', html)
    for asset in re.findall(r'(?:src|href)="/static/([^"]+)"', html):
        assert (ROOT / 'web' / 'static' / asset).is_file(), asset


@pytest.mark.parametrize('path', ['web/static/app.js', 'web/static/index.html', 'web/server/app.py'])
def test_no_encoding_damage(path):
    """A cp1252 round-trip once turned '…', '·', '→' and '✓' into '?'. Keep it from coming back."""
    text = (ROOT / path).read_text(encoding='utf-8')
    assert '�' not in text
    damaged = ['exercises?', 'Running?', 'Preparing?', 'retrying?', 'workspace?', 'lab shell?',
               "'? Completed", ' ? Start the lab', ' ? real kubectl', ' ? 2 workers', 'kind-cka-14d ? ']
    assert [d for d in damaged if d in text] == []


def test_scripts_are_executable_in_git():
    """Windows checkouts drop the +x bit; the git index is what Linux/macOS users get."""
    out = subprocess.run(['git', 'ls-files', '-s', '--', '*.sh'], cwd=ROOT, capture_output=True, text=True)
    if out.returncode != 0 or not out.stdout:
        pytest.skip('not a git checkout')
    modes = {line.split()[3]: line.split()[0] for line in out.stdout.splitlines()}
    assert [f for f, m in modes.items() if m != '100755'] == []
