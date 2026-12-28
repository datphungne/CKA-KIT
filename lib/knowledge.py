"""Per-exercise theory: days/dayNN/knowledge/NN.i.md rendered to safe HTML."""
from pathlib import Path

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]


def _link_open(renderer, tokens, idx, options, env):
    tokens[idx].attrSet('target', '_blank')
    tokens[idx].attrSet('rel', 'noopener noreferrer')
    return renderer.renderToken(tokens, idx, options, env)


# html=False escapes raw HTML; markdown-it also refuses javascript: links.
_markdown = MarkdownIt('commonmark', {'html': False}).enable('table')
_markdown.add_render_rule('link_open', _link_open)


def render(text: str) -> str:
    return _markdown.render(text)


def load_knowledge(day: int) -> dict[str, str]:
    folder = ROOT / 'days' / f'day{int(day):02d}' / 'knowledge'
    files = sorted(folder.glob('*.md'), key=lambda p: [int(n) for n in p.stem.split('.')])
    return {p.stem: render(p.read_text(encoding='utf-8')) for p in files}
