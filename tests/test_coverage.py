"""Behavioral regressions for the missing CKA competencies added to the kit."""
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess

import pytest

from workshops import check_task, current_condition, load_workshop
from hints import load_hints
from curriculum import load_catalog

ROOT=Path(__file__).resolve().parents[1]
BASH=shutil.which('bash')


@pytest.mark.skipif(not BASH,reason='bash not installed')
@pytest.mark.parametrize('lesson',sorted((ROOT/'admin/vm').glob('[0-9][0-9]-*.md')),ids=lambda p:p.stem)
def test_vm_reference_commands_have_valid_shell_syntax(lesson):
    blocks=re.findall(r'```bash\n(.*?)\n```',lesson.read_text(encoding='utf-8'),re.S)
    assert blocks
    for block in blocks:
        result=subprocess.run([BASH,'-n'],input=block,text=True,capture_output=True)
        assert result.returncode==0,result.stderr


def ready_pod():
    return {'kind':'Pod','spec':{'containers':[{}]},'status':{'phase':'Running','containerStatuses':[{'ready':True}]}}


def test_gateway_conditions_must_describe_current_generation():
    obj={'metadata':{'generation':3},'status':{'conditions':[{'type':'Programmed','status':'True','observedGeneration':2}]}}
    assert not current_condition(obj,'Programmed')
    obj['status']['conditions'][0]['observedGeneration']=3
    assert current_condition(obj,'Programmed')
    obj['status']['conditions'][0]['status']='False'
    assert not current_condition(obj,'Programmed')


def test_route_rejects_success_status_from_other_parent_or_controller():
    route={'metadata':{'generation':2},'status':{'parents':[{'controllerName':'traefik.io/gateway-controller','parentRef':{'name':'other'},'conditions':[
        {'type':t,'status':'True','observedGeneration':2} for t in ('Accepted','ResolvedRefs')]}]}}
    task={'checks':[{'type':'route_conditions','name':'route','gateway':'wanted'}]}
    run=lambda *args:(True,json.dumps(route))
    assert check_task(task,'cka-d03-workshop',run)
    route['status']['parents'][0]['parentRef']['name']='wanted'
    assert not check_task(task,'cka-d03-workshop',run)
    route['status']['parents'][0]['controllerName']='another/controller'
    assert check_task(task,'cka-d03-workshop',run)


def test_loadbalancer_uses_assigned_external_ip_and_requires_actual_http():
    service={'spec':{'clusterIP':'10.96.0.10'},'status':{'loadBalancer':{'ingress':[{'ip':'172.19.255.220'}]}}}
    calls=[]
    def run(*args):
        calls.append(args)
        if 'get' in args:return True,json.dumps(ready_pod() if 'Pod' in args else service)
        return True,'Welcome to nginx'
    task={'checks':[{'type':'service_http','pod':'client','name':'web','external':True,'contains':['Welcome to nginx']}]}
    assert not check_task(task,'cka-d03-workshop',run)
    assert calls[-1][-1]=='http://172.19.255.220'
    service['status']['loadBalancer']['ingress']=[]
    assert check_task(task,'cka-d03-workshop',run)
    service['status']['loadBalancer']['ingress']=[{'ip':'172.19.255.220'}]
    def broken(*args):return run(*args) if 'get' in args else (False,'connection refused')
    assert check_task(task,'cka-d03-workshop',broken)


def test_operator_requires_real_owner_and_current_reconciliation():
    app={'metadata':{'uid':'actual','generation':2},'status':{'observedGeneration':2,'conditions':[{'type':'Ready','status':'True','observedGeneration':2}]}}
    child={'kind':'Deployment','metadata':{'generation':1,'ownerReferences':[{'uid':'fake','kind':'WebApp','controller':True}]},'spec':{'replicas':2},'status':{'observedGeneration':1,'readyReplicas':2,'updatedReplicas':2}}
    task={'checks':[{'type':'operator_child','name':'demo','replicas':2}]}
    run=lambda *args:(True,json.dumps(app if 'webapps.training.cka.io' in args else child))
    assert check_task(task,'cka-d20-workshop',run)
    child['metadata']['ownerReferences'][0]['uid']='actual'
    assert not check_task(task,'cka-d20-workshop',run)
    app['status']['observedGeneration']=1
    assert check_task(task,'cka-d20-workshop',run)


def test_vm_work_is_never_auto_passed_from_a_report():
    tasks=[t for t in load_workshop(5)['tasks'] if t.get('manual')]
    assert len(tasks)==7 and all(t.get('manual') and not t['checks'] for t in tasks)
    assert [t['id'] for t in tasks]==[f'05.{i}' for i in range(13,20)]
    assert all(not load_hints(5)[t['id']]['automated'] for t in tasks)
    assert len(list((ROOT/'admin/vm').glob('[0-9][0-9]-*.md')))==7


def test_original_workshops_are_retained_with_their_solutions_and_grading():
    spec=importlib.util.spec_from_file_location('workshop_build',ROOT/'materials/workshops/build.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    for day,builders in module.PLAN.items():
        old=[builder(day,index) for index,builder in enumerate(builders,6)]
        current=load_workshop(day)['tasks']
        assert current[:7]==[lab['runtime'] for lab in old]
        hints=load_hints(day)
        for lab in old:
            assert hints[lab['runtime']['id']]['solution']==lab['hint']['solution']


def test_catalog_matches_hints_and_retains_every_original_exercise():
    catalog=load_catalog()
    assert catalog['totalExercises']==sum(d['exerciseCount'] for d in catalog['days'])
    old=[d for d in catalog['days'] if d.get('kind')!='chapter']
    assert sum(d['exerciseCount'] for d in old)==253
    for day in old:
        hints=load_hints(day['day'])
        assert day['exerciseCount']==len(hints)
        assert day['manualCount']==sum(not h['automated'] for h in hints.values())
        assert {f'{day["day"]:02d}.{i}' for i in range(1,13)}<=hints.keys()


def test_ip_pool_stays_inside_kind_and_skips_occupied_range():
    spec=importlib.util.spec_from_file_location('network_pool',ROOT/'cluster/network_pool.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    network={'Name':'kind','IPAM':{'Config':[{'Subnet':'172.19.0.0/16','Gateway':'172.19.0.1'}]},'Containers':{}}
    assert module.select_pool(network)=='172.19.255.216-172.19.255.223'
    network['Containers']['node']={'IPv4Address':'172.19.255.220/16'}
    assert module.select_pool(network)=='172.19.255.200-172.19.255.207'
    network['Name']='host'
    with pytest.raises(ValueError):module.select_pool(network)
