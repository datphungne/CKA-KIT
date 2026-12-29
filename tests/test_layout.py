"""The console offers two layouts on one page; the choice must not reload it."""
import re
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / 'web' / 'static'


def read(name):
    return (STATIC / name).read_text(encoding='utf-8')


def test_page_offers_both_layouts_and_starts_on_the_original():
    html = read('index.html')
    assert re.findall(r'<option value="(\w+)"', html) == ['classic', 'vscode']
    assert re.search(r'<link[^>]+id="vscodeSheet"[^>]+disabled', html)
    assert '/static/layout.js' in html


def test_switching_never_reloads_the_page():
    """A reload would drop the terminal session."""
    script = read('layout.js')
    assert 'location.reload' not in script and 'location.href' not in script


def test_editor_only_controls_stay_hidden_in_the_original_layout():
    assert '.vs-only{display:none!important}' in read('style.css')


def test_editor_layout_pictures_follow_the_panel_width():
    rule = re.search(r'\.knowledge img\{([^}]*)\}', read('vscode.css')).group(1)
    assert 'width:100%' in rule.split(';')
