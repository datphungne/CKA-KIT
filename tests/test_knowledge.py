"""Per-exercise knowledge: rendered safely, complete, and served with the chapter."""
import re
from pathlib import Path
from urllib.parse import urlparse

from fastapi.testclient import TestClient

import app as console
from chapters import load_chapter
from curriculum import load_catalog
from hints import EXAM_DOC_HOSTS
from knowledge import load_knowledge, render

ROOT = Path(__file__).resolve().parents[1]
SECTIONS = ('## Là gì', '## Lệnh và YAML mẫu', '## Lỗi hay gặp', '## Mẹo thi')


def chapter_days():
    return [d['day'] for d in load_catalog()['days'] if d.get('kind') == 'chapter']


def client():
    return TestClient(console.app, base_url='http://127.0.0.1:8765', client=('172.20.0.1', 50000))


def test_raw_html_is_escaped():
    assert '<script' not in render('<script>x</script>')


def test_javascript_link_not_rendered():
    assert 'href="javascript:' not in render('[a](javascript:alert(1))')


def test_links_open_safely():
    html = render('[a](https://kubernetes.io/docs/)')
    assert 'target="_blank"' in html and 'rel="noopener noreferrer"' in html


def test_every_chapter_task_has_knowledge():
    for day in chapter_days():
        assert list(load_knowledge(day)) == [t['id'] for t in load_chapter(day)['tasks']]


def test_knowledge_structure():
    for day in chapter_days():
        for file in (ROOT / 'days' / f'day{day}' / 'knowledge').glob('*.md'):
            text = file.read_text(encoding='utf-8')
            assert all(s in text for s in SECTIONS), file.name
            links = re.findall(r'(?<!!)\[[^\]]*\]\((\S+?)\)', text)  # pictures are checked in test_chapters
            assert links, file.name
            assert all(urlparse(u).hostname in EXAM_DOC_HOSTS for u in links), file.name


def test_day_api_returns_knowledge():
    assert '21.1' in client().get('/api/day/21').json()['knowledge']


def test_old_day_has_no_knowledge():
    assert load_knowledge(1) == {}


def test_static_files_are_revalidated():
    """Otherwise a browser keeps the old stylesheet and script after an update."""
    assert client().get('/static/style.css').headers['cache-control'] == 'no-cache'


def test_pictures_follow_the_panel_width():
    css = (ROOT / 'web' / 'static' / 'style.css').read_text(encoding='utf-8')
    rule = re.search(r'\.knowledge img\{([^}]*)\}', css).group(1)
    assert 'width:100%' in rule.split(';')
