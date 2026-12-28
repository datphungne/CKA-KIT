"""Prove chapters on the real lab: untouched lab fails everything, reference solutions pass everything.

Usage: .venv/Scripts/python.exe materials/chapters/live_check.py 22 [23 ...]
Refuses to run while the learner has files or an active lab; restores their progress afterwards.
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONSOLE = 'cka-kit-console-1'
for extra in ('tests', 'lib'):
    sys.path.insert(0, str(ROOT / extra))


def out(*args, check=True, **kwargs):
    return subprocess.run(list(args), capture_output=True, text=True, encoding='utf-8', errors='replace',
                          check=check, cwd=ROOT, **kwargs).stdout


def main(days):
    files = [f for f in out('docker', 'exec', CONSOLE, 'find', '/workspace/answers', '-type', 'f').split()
             if not f.endswith('/progress.json')]
    active = re.findall(r'namespace/cka-d\d\d\S*', out('docker', 'exec', 'cka-14d-control-plane', 'kubectl', '--kubeconfig',
                                                       '/etc/kubernetes/admin.conf', 'get', 'ns', '-o', 'name'))
    if files or active:
        sys.exit(f'REFUSED: the learner seems to be working. files={files[:5]} namespaces={active}')
    saved = out('docker', 'exec', CONSOLE, 'sh', '-c', 'cat /workspace/answers/progress.json 2>/dev/null', check=False)
    out('docker', 'compose', 'up', '-d', '--build')

    from test_integration import call, run_action
    for _ in range(60):
        try:
            if call('/api/status')['ready']:
                break
        except Exception:
            pass
        time.sleep(4)
    ok = True
    try:
        for day in days:
            setup = run_action('setup', day)
            if setup['code'] != 0:
                print(f'Day {day}: SETUP FAILED\n{setup["output"][-3000:]}')
                ok = False
                continue
            untouched = run_action('verify', day)['output']
            trivial = re.findall(r'\[PASS\]\s+(\S+ .*)', untouched)
            warned = re.findall(r'\[WARN\].*', untouched)
            if trivial or warned:
                print(f'Day {day}: passes without any work: {trivial} {warned}')
                ok = False
            env = dict(os.environ, CKA_INTEGRATION='1', CKA_DAYS=str(day), PYTHONIOENCODING='utf-8')
            done = subprocess.run([sys.executable, '-m', 'pytest', 'tests/test_solutions.py', '-q'], cwd=ROOT, env=env,
                                  capture_output=True, text=True, encoding='utf-8', errors='replace')
            if done.returncode or '1 passed' not in done.stdout:
                print(f'Day {day}: SOLUTIONS FAILED\n{done.stdout[-5000:]}')
                ok = False
            else:
                print(f'Day {day}: untouched lab fails, all solutions pass')
    finally:
        subprocess.run(['docker', 'exec', '-i', CONSOLE, 'sh', '-c', 'cat > /workspace/answers/progress.json'],
                       input=saved or json.dumps({'version': 1, 'passed': {}}), text=True, encoding='utf-8', check=True)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main([int(d) for d in sys.argv[1:]])
