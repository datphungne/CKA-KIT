"""Behavioral grading tests for the expanded curriculum, without a cluster."""
import copy
import json
from pathlib import Path
import pytest
from workshops import load_workshop, subset, is_ready, check_task, clear_answers
from hints import load_hints
from curriculum import exercise_count

@pytest.mark.parametrize('day',range(1,21))
def test_all_workshops_have_requirements_and_no_baseline_pass(day):
    data=load_workshop(day)
    assert len(data['tasks'])==exercise_count(day)-5
    for task in data['tasks']:
        if task.get('manual'):
            assert day==5 and int(task['id'].split('.')[1])>=13 and not task['seed'] and not task['checks']
            assert not load_hints(day)[task['id']]['automated']
            assert 'VM ONLY' in load_hints(day)[task['id']]['solution']
            continue
        assert len(task['checks'])>=3
        assert any(c['type']=='resource' for c in task['checks'])
        assert any(c['type']=='ready' for c in task['checks'])
        assert any(c['type']=='file' for c in task['checks'])
        assert all(not c['name'].startswith('answers/') for c in task['checks'] if c['type']=='file')
        assert check_task(task,data['namespace'],lambda *args:(False,''))
        solution=load_hints(day)[task['id']]['solution']
        assert data['namespace'] in solution
        assert 'MANIFEST' in solution or 'kubectl apply -k' in solution


def test_subset_accepts_api_defaults_and_reordered_named_items():
    assert subset({'containers':[{'name':'web','image':'nginx:1.27'}]}, {'containers':[{'name':'metrics','image':'x'},{'name':'web','image':'nginx:1.27','ports':[80]}],'dnsPolicy':'ClusterFirst'})
    assert not subset({'port':80},{'port':8080})
    assert not subset({'enabled':False},{'enabled':0})


def test_ready_rejects_stale_rollout_and_terminating_pod():
    deployment={'kind':'Deployment','metadata':{'generation':3},'spec':{'replicas':2},'status':{'observedGeneration':2,'readyReplicas':2,'updatedReplicas':2}}
    assert not is_ready(deployment)
    deployment['status']['observedGeneration']=3
    assert is_ready(deployment)
    pod={'kind':'Pod','metadata':{'deletionTimestamp':'now'},'spec':{'containers':[{}]},'status':{'phase':'Running','containerStatuses':[{'ready':True}]}}
    assert not is_ready(pod)


def test_permission_denial_requires_an_authoritative_no():
    task={'checks':[{'type':'auth','sa':'reader','verb':'get','resource':'secrets','allowed':False}]}
    assert check_task(task,'cka-d01-workshop',lambda *args:(False,'connection refused'))
    assert not check_task(task,'cka-d01-workshop',lambda *args:(False,'no'))


def test_network_denial_tests_service_ip_instead_of_dns():
    calls=[]
    def run(*args):
        calls.append(args)
        if 'get' in args:
            if 'Pod' in args:return True,json.dumps({'kind':'Pod','spec':{'containers':[{}]},'status':{'phase':'Running','containerStatuses':[{'ready':True}]}})
            return True,json.dumps({'spec':{'clusterIP':'10.96.0.21'}})
        return True,'blocked'
    assert not check_task({'checks':[{'type':'blocked','pod':'client','host':'api'}]},'cka-d01-workshop',run)
    assert calls[-1][-1]=='http://10.96.0.21'


def test_evidence_cannot_escape_answers_directory(tmp_path):
    outside=tmp_path/'private.txt';outside.write_text('proof')
    answers=tmp_path/'answers';answers.mkdir()
    task={'checks':[{'type':'file','name':'../private.txt','contains':['proof']}]}
    assert check_task(task,'cka-d01-workshop',lambda *args:(False,''),answers)


def test_end_lab_only_deletes_the_selected_days_evidence(tmp_path,monkeypatch):
    import workshops,session_files
    monkeypatch.setattr(workshops,'ROOT',tmp_path)
    monkeypatch.setattr(session_files,'ROOT',tmp_path)
    answers=tmp_path/'answers';answers.mkdir()
    (answers/'day01-report.txt').write_text('old')
    (answers/'day01-overlay').mkdir();(answers/'day01-overlay'/'kustomization.yaml').write_text('old')
    (answers/'day02-report.txt').write_text('keep')
    (answers/'notes.txt').write_text('keep')
    clear_answers(1)
    assert sorted(p.name for p in answers.iterdir())==['day02-report.txt','notes.txt']
