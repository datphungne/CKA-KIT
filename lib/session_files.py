"""Disposable per-day workspaces, mounted as /workspace in learner containers."""
from __future__ import annotations

import atexit
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading

from safety import MAX_DAY, snapshot

ROOT = Path(__file__).resolve().parents[1]
_prepare_lock = threading.Lock()
# Only these existing exercises consume repository-provided starter files.
STARTER_ASSETS = {
    6: ('charts/mini-web', 'materials/kustomize'),
    20: ('charts/mini-web', 'charts/training-operator', 'materials/kustomize/base'),
    29: ('charts/mini-web', 'charts/training-operator', 'materials/kustomize/base'),
}


def workspace_root(day: int) -> Path:
    if not 1 <= int(day) <= MAX_DAY:
        raise ValueError('Invalid day')
    base = (ROOT / 'answers').resolve()
    target = base / f'day{int(day):02d}'
    if target.is_symlink() or target.resolve().parent != base:
        raise ValueError('Workspace must stay inside the lab file volume')
    return target


def answer_root(day: int) -> Path:
    target = workspace_root(day) / 'answers'
    if target.is_symlink():
        raise ValueError('Answers directory cannot be a symlink')
    return target


def prepare_workspace(day: int) -> Path:
    with _prepare_lock:
        target = workspace_root(day)
        fresh = not target.exists()
        target.mkdir(parents=True, exist_ok=True)
        answers = target / 'answers'
        if answers.is_symlink():
            raise ValueError('Answers directory cannot be a symlink')
        answers.mkdir(exist_ok=True)
        if fresh:
            for name in STARTER_ASSETS.get(int(day), ()):
                source = ROOT / name
                if source.is_dir():
                    destination = target / name
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copytree(source, destination)
        return target


def prune_unused_starters(day: int) -> None:
    """One-time upgrade of old workspaces; preserve learner edits and custom files."""
    target = workspace_root(day)
    if not target.is_dir():
        return
    allowed = tuple(Path(name) for name in STARTER_ASSETS.get(int(day), ()))
    def needed(relative):
        return any(relative == name or name in relative.parents for name in allowed)
    sources = [ROOT / 'WORKBOOK.md']
    directories = []
    for name in ('materials', 'charts'):
        source = ROOT / name
        if source.is_dir():
            sources.extend(p for p in source.rglob('*') if p.is_file())
            directories.extend(p for p in source.rglob('*') if p.is_dir())
            directories.append(source)
    for source in sources:
        relative = source.relative_to(ROOT)
        candidate = target / relative
        if (not needed(relative) and source.is_file() and not candidate.is_symlink()
                and candidate.is_file() and candidate.resolve().is_relative_to(target)
                and candidate.read_bytes() == source.read_bytes()):
            candidate.unlink()
    for source in sorted(directories, key=lambda p: len(p.parts), reverse=True):
        relative = source.relative_to(ROOT)
        candidate = target / relative
        if not needed(relative) and not candidate.is_symlink() and candidate.resolve().is_relative_to(target):
            try:
                candidate.rmdir()
            except OSError:
                pass


def clear_workspace(day: int) -> None:
    target = workspace_root(day)
    if target.exists():
        shutil.rmtree(target)  # Does not follow symlinks inside the workspace.


def stop_terminals(day: int, run=subprocess.run) -> None:
    workspace_root(day)  # Validate before constructing Docker filters.
    query = ['docker', 'ps', '-aq', '--filter', 'label=cka-kit.terminal=1',
             '--filter', f'label=cka-kit.day={int(day):02d}']
    result = run(query, check=True, capture_output=True, text=True, timeout=20)
    ids = result.stdout.split()
    if not all(re.fullmatch('[a-f0-9]{12,64}', value) for value in ids):
        raise ValueError('Unexpected terminal container ID')
    if ids:
        run(['docker', 'rm', '-f', *ids], check=True, timeout=30)
    remaining = run(query, check=True, capture_output=True, text=True, timeout=20)
    if remaining.stdout.strip():
        raise RuntimeError('Lab terminals are still running; workspace cleanup stopped')


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('prepare', 'stop', 'prune'):
        sys.exit('Usage: session_files.py prepare|stop|prune DAY')
    day = int(sys.argv[2])
    workspace_root(day)
    config = snapshot(day)
    os.environ['KUBECONFIG'] = config
    atexit.register(lambda: Path(config).unlink(missing_ok=True))
    if sys.argv[1] == 'prepare':
        print(prepare_workspace(day))
    elif sys.argv[1] == 'prune':
        prune_unused_starters(day)
    else:
        stop_terminals(day)
