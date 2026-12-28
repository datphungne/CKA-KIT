"""Single-day resource lifecycle, independent of browser memory."""
import json
import subprocess

import pytest

from day_session import other_days, end_other_days


@pytest.fixture(autouse=True)
def isolated_files(tmp_path,monkeypatch):
    import day_session
    monkeypatch.setattr(day_session,'ROOT',tmp_path)


def test_discovery_keeps_current_day_and_ignores_unrelated_namespaces():
    names={'cka-d01','cka-d01-workshop','cka-d07-workshop','cka-d18-frontend',
           'cka-d20','production','kube-system','cka-d7','cka-d22','cka-d01-other'}
    assert other_days(1,names)==[7,18,20]
    assert other_days(7,names)==[1,18,20]


@pytest.mark.parametrize('day',[0,22,-1])
def test_invalid_target_is_rejected_before_any_command(day):
    def never(*args,**kwargs):
        pytest.fail('Command executed for an invalid day')
    with pytest.raises(ValueError):
        end_other_days(day,run=never)


def test_cleanup_waits_for_each_old_day_and_never_cleans_the_target():
    calls=[]
    def run(args,**kwargs):
        assert kwargs['check'] is True
        calls.append(args)
        if args[:3]==['kubectl','get','namespaces']:
            return subprocess.CompletedProcess(args,0,json.dumps({'items':[
                {'metadata':{'name':n}} for n in ['cka-d01','cka-d01-workshop','cka-d04','cka-d18-frontend','kube-system']]}))
        return subprocess.CompletedProcess(args,0)
    end_other_days(1,run=run)
    assert len(calls)==3
    assert calls[1][0]=='bash' and calls[1][1].replace('\\','/').endswith('/day04/cleanup.sh')
    assert calls[2][1].replace('\\','/').endswith('/day18/cleanup.sh')


def test_cleanup_failure_stops_transition_before_later_days():
    calls=[]
    def run(args,**kwargs):
        calls.append(args)
        if args[0]=='kubectl':
            return subprocess.CompletedProcess(args,0,json.dumps({'items':[
                {'metadata':{'name':'cka-d01'}},{'metadata':{'name':'cka-d02'}}]}))
        raise subprocess.CalledProcessError(1,args)
    with pytest.raises(subprocess.CalledProcessError):
        end_other_days(3,run=run)
    assert len(calls)==2


def test_discovery_failure_never_assumes_cluster_is_empty():
    calls=[]
    def run(args,**kwargs):
        calls.append(args)
        raise subprocess.CalledProcessError(1,args)
    with pytest.raises(subprocess.CalledProcessError):
        end_other_days(2,run=run)
    assert len(calls)==1


def test_switch_ends_a_file_only_session_before_any_lab_is_seeded(tmp_path):
    folder=tmp_path/'answers'/'day01'
    folder.mkdir(parents=True)
    (folder/'test.yaml').write_text('unfinished')
    calls=[]
    def run(args,**kwargs):
        calls.append(args)
        return subprocess.CompletedProcess(args,0,'{"items":[]}')
    end_other_days(2,run=run)
    assert len(calls)==2
    assert calls[1][1].replace('\\','/').endswith('/day01/cleanup.sh')
