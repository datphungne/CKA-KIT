import pathlib
def edit(f, pairs):
    p = pathlib.Path(f); s = p.read_bytes().decode('utf-8'); crlf = '\r\n' in s; s = s.replace('\r\n', '\n')
    for old, new in pairs:
        assert s.count(old) >= 1, (f, old)
        s = s.replace(old, new, 1)
    p.write_bytes((s.replace('\n', '\r\n') if crlf else s).encode('utf-8'))
edit('lib/safety.py', [('MAX_DAY = 21  # days 1..20, then chapters from 21',
    "# Days 1..20 plus the chapters from 21 onwards, as listed in the catalog.\nMAX_DAY = max(d['day'] for d in json.loads((Path(__file__).resolve().parents[1]\n              / 'web/static/curriculum.json').read_text(encoding='utf-8'))['days'])"),
    ('import tempfile\n', 'import tempfile\nfrom pathlib import Path\n')])
edit('lib/common.sh', [('1[0-9]|2[01])$', '[12][0-9]|30)$')])
edit('lib/workshops.py', [("        elif kind=='blocked':",
"""        elif kind=='node_file':
            if c['node'] not in ('cka-14d-control-plane','cka-14d-worker','cka-14d-worker2'):raise ValueError('Not a lab node')
            ok,_=run('docker','exec',c['node'],'test','-s',c['path']);detail=f"{c['path']} on {c['node']}"
        elif kind=='blocked':""")])
edit('tests/test_app.py', [("range(1, 22))\ndef test_every_day", "range(1, console.MAX_DAY + 1))\ndef test_every_day"),
    ("[0, 22, 99])", "[0, 31, 99])"), ("{'action': 'setup', 'day': 22},", "{'action': 'setup', 'day': 31},"),
    ("    for day in range(1, 22):\n        args = console", "    for day in range(1, console.MAX_DAY + 1):\n        args = console"),
    ("'/ws/terminal/22'", "'/ws/terminal/31'")])
edit('tests/test_repository.py', [("range(1, 22)]", "range(1, 1 + max(d['day'] for d in load_catalog()['days']))]"),
    ('from curriculum import exercise_count', 'from curriculum import exercise_count, load_catalog'),
    ("['0', '22', 'abc'", "['0', '31', 'abc'")])
edit('tests/test_day_session.py', [('[0,22,-1]', '[0,31,-1]'), ("'cka-d22'", "'cka-d31'")])
edit('tests/test_safety.py', [('[0, 22, -1]', '[0, 31, -1]')])
edit('tests/test_session_files.py', [('(0,22,-1)', '(0,31,-1)')])
edit('tests/test_solutions.py', [('range(1, 22)))', 'range(1, 31)))')])
edit('tests/test_hints.py', [('range(1, 21)', 'range(1, 1 + max(d["day"] for d in __import__("curriculum").load_catalog()["days"]))')])
