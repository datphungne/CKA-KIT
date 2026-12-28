import subprocess

import pytest

import session_files


@pytest.fixture(autouse=True)
def isolated_root(tmp_path,monkeypatch):
    monkeypatch.setattr(session_files,'ROOT',tmp_path)


def test_all_file_names_and_nested_directories_are_disposable(tmp_path):
    current=session_files.prepare_workspace(1)
    (current/'test.yaml').write_text('pod')
    (current/'.notes').write_text('hidden')
    (current/'answers'/'anything.txt').write_text('proof')
    (current/'my-files').mkdir()
    (current/'my-files'/'nested.yaml').write_text('nested')
    other=session_files.prepare_workspace(2)
    (other/'keep.txt').write_text('other day')
    session_files.clear_workspace(1)
    assert not current.exists()
    assert (other/'keep.txt').read_text()=='other day'
    assert not (session_files.prepare_workspace(1)/'test.yaml').exists()


def test_reconnect_preserves_the_current_session_files(tmp_path):
    first=session_files.prepare_workspace(3)
    (first/'manifest.yaml').write_text('working')
    assert session_files.prepare_workspace(3)==first
    assert (first/'manifest.yaml').read_text()=='working'


def test_course_templates_are_copies_not_shared_mutable_files(tmp_path):
    chart=tmp_path/'charts'/'mini-web'
    chart.mkdir(parents=True)
    (chart/'values.yaml').write_text('replicas: 1')
    first=session_files.prepare_workspace(6)
    (first/'charts'/'mini-web'/'values.yaml').write_text('replicas: 9')
    second=session_files.prepare_workspace(20)
    assert (second/'charts'/'mini-web'/'values.yaml').read_text()=='replicas: 1'


@pytest.mark.parametrize('day',list(range(1,6))+list(range(7,20)))
def test_days_without_starter_files_have_only_the_answer_directory(tmp_path,day):
    (tmp_path/'WORKBOOK.md').write_text('entire workbook')
    (tmp_path/'charts').mkdir()
    (tmp_path/'charts'/'unrelated').write_text('chart')
    workspace=session_files.prepare_workspace(day)
    assert sorted(p.name for p in workspace.iterdir())==['answers']


def test_only_the_templates_needed_for_day20_are_seeded(tmp_path):
    for name in ('materials/kustomize/base/deployment.yaml',
                 'materials/kustomize/overlays/exam/kustomization.yaml',
                 'materials/workshops/build.py','charts/mini-web/Chart.yaml',
                 'charts/training-operator/Chart.yaml','charts/training-operator/files/controller.py'):
        path=tmp_path/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('starter')
    workspace=session_files.prepare_workspace(20)
    files={str(p.relative_to(workspace)).replace('\\','/') for p in workspace.rglob('*') if p.is_file()}
    assert files=={'materials/kustomize/base/deployment.yaml','charts/mini-web/Chart.yaml',
                  'charts/training-operator/Chart.yaml','charts/training-operator/files/controller.py'}


def test_upgrading_existing_workspaces_keeps_learner_files_and_edits(tmp_path):
    source=tmp_path/'materials'/'kustomize'/'base';source.mkdir(parents=True)
    (source/'deployment.yaml').write_text('stock')
    (tmp_path/'WORKBOOK.md').write_text('stock book')
    workspace=session_files.prepare_workspace(1)
    (workspace/'WORKBOOK.md').write_text('stock book')
    old=workspace/'materials'/'kustomize'/'base';old.mkdir(parents=True)
    (old/'deployment.yaml').write_text('learner edited this')
    (workspace/'test.yaml').write_text('my work')
    session_files.prune_unused_starters(1)
    assert not (workspace/'WORKBOOK.md').exists()
    assert (workspace/'test.yaml').read_text()=='my work'
    assert (old/'deployment.yaml').read_text()=='learner edited this'


def test_invalid_day_cannot_select_a_parent_directory():
    for day in (0,21,-1):
        with pytest.raises(ValueError):session_files.workspace_root(day)


def test_stop_targets_all_terminals_for_only_that_day():
    calls=[]
    outputs=iter(['a'*12+'\n'+'b'*12,''])
    def run(args,**kwargs):
        calls.append(args)
        return subprocess.CompletedProcess(args,0,next(outputs) if args[1]=='ps' else '')
    session_files.stop_terminals(4,run=run)
    assert 'label=cka-kit.terminal=1' in calls[0]
    assert 'label=cka-kit.day=04' in calls[0]
    assert calls[1]==['docker','rm','-f','a'*12,'b'*12]


def test_files_are_not_considered_safe_to_remove_while_terminals_remain():
    def run(args,**kwargs):return subprocess.CompletedProcess(args,0,'a'*12 if args[1]=='ps' else '')
    with pytest.raises(RuntimeError):session_files.stop_terminals(2,run=run)
