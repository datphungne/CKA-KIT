"""Read-only workshop grading and guarded seeding for exercises 6 onward.

Runtime requirements are separate from reference solutions. All commands target the
verified kind lab; no learner-provided commands are evaluated by the console.
"""
from __future__ import annotations
import json
import os
import shlex
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]

def load_workshop(day):
    from safety import MAX_DAY
    if not 1<=int(day)<=MAX_DAY:raise ValueError('Invalid day')
    from chapters import is_chapter
    if is_chapter(int(day)):return {'namespace':f'cka-d{int(day):02d}-workshop','tasks':[]}
    data=json.loads((ROOT/'days'/f'day{int(day):02d}'/'workshop.json').read_text(encoding='utf-8'))
    if data['namespace']!=f'cka-d{int(day):02d}-workshop':raise ValueError('Invalid workshop namespace')
    from curriculum import exercise_count
    if [t['id'] for t in data['tasks']]!=[f'{int(day):02d}.{i}' for i in range(6,exercise_count(day)+1)]:raise ValueError('Invalid workshop exercise IDs')
    return data

def subset(expected,actual):
    """Unordered list containment allows API defaults and harmless extra fields."""
    if isinstance(expected,dict):return isinstance(actual,dict) and all(k in actual and subset(v,actual[k]) for k,v in expected.items())
    if isinstance(expected,list):return isinstance(actual,list) and all(any(subset(v,a) for a in actual) for v in expected)
    return type(expected) is type(actual) and expected==actual

def value_at(data,parts):
    try:
        for part in parts:data=data[part]
        return data
    except (KeyError,IndexError,TypeError):return None

def is_ready(obj):
    if not obj or obj.get('metadata',{}).get('deletionTimestamp'):return False
    kind=obj.get('kind');status=obj.get('status',{});spec=obj.get('spec',{})
    if kind=='Pod':
        containers=status.get('containerStatuses',[])
        inits=status.get('initContainerStatuses',[])
        return status.get('phase')=='Running' and len(containers)==len(spec.get('containers',[]))>0 and all(c.get('ready') for c in containers) and all(c.get('state',{}).get('terminated',{}).get('exitCode')==0 or c.get('started') for c in inits)
    if kind in ('Deployment','StatefulSet'):
        count=spec.get('replicas',1)
        return status.get('observedGeneration',0)>=obj.get('metadata',{}).get('generation',1) and status.get('readyReplicas',0)==count and status.get('updatedReplicas',0)==count
    if kind=='Job':return status.get('succeeded',0)>=spec.get('completions',1)
    if kind=='PersistentVolumeClaim':return status.get('phase')=='Bound'
    return False

def unshell(argv):
    """`sh -c "sleep 3600"` runs the same command as `sleep 3600`; grade them alike."""
    if len(argv)!=3 or argv[0] not in ('sh','bash','/bin/sh','/bin/bash') or argv[1]!='-c':
        return argv
    try:
        words=shlex.split(argv[2])
    except ValueError:
        return argv
    return words[1:] if words[:1]==['exec'] else words


def check_task(task,namespace,run,answers=ROOT/'answers'):
    """Return actionable failures. `run(*argv)` returns (success, stdout)."""
    cache={}
    def get(kind,name,ns=namespace):
        key=(kind,name,ns)
        if key not in cache:
            ok,out=run('kubectl','-n',ns,'get',kind,name,'-o','json')
            try:cache[key]=json.loads(out) if ok else {}
            except json.JSONDecodeError:cache[key]={}
        return cache[key]
    def execute(c):
        args=['kubectl','-n',namespace,'exec',c['pod']]
        if c.get('container'):args+=['-c',c['container']]
        return run(*args,'--',*c['args'])
    failures=[]
    for c in task['checks']:
        kind=c['type'];ok=False;detail=kind
        if kind in ('resource','ready','field','missing_field'):
            where=c.get('namespace',namespace)
            if where!=namespace and not where.startswith(namespace+'-'):raise ValueError('Check outside the lab namespaces')
            current=get(c['kind'],c['name'],where);detail=f"{c['kind']}/{c['name']} {kind}"
            if kind=='resource':ok=bool(current) and subset(c['expected'],current)
            elif kind=='ready':ok=is_ready(current)
            elif kind=='field':ok=bool(current) and value_at(current,c['path'])==c['equals']
            else:ok=bool(current) and value_at(current,c['path']) is None
        elif kind=='exec':
            success,out=execute(c);ok=success and (out.strip()==c['equals'] if 'equals' in c else all(s in out for s in c.get('contains',[])));detail=f"runtime check in Pod/{c['pod']}"
        elif kind=='logs':
            args=['kubectl','-n',namespace,'logs',f"{c['kind']}/{c['name']}",'--tail=40']
            if c.get('container'):args+=['-c',c['container']]
            success,out=run(*args);detail=f"logs from {c['kind']}/{c['name']}"
            ok=(success and all(s in out for s in c.get('contains',[]))
                and set(c.get('lines',[]))<={line.strip() for line in out.splitlines()})
        elif kind=='argv':
            container=(get('Pod',c['name']).get('spec',{}).get('containers') or [{}])[0]
            ok=unshell(container.get('command',[])+container.get('args',[]))==c['equals'];detail=f"Pod/{c['name']} runs {' '.join(c['equals'])}"
        elif kind=='auth':
            success,out=run('kubectl','-n',namespace,'auth','can-i',c['verb'],c['resource'],'--as',c.get('user') or f"system:serviceaccount:{namespace}:{c['sa']}")
            ok=(success and out.strip()=='yes') if c['allowed'] else (not success and out.strip()=='no');detail=f"{c.get('user') or c['sa']}: {c['verb']} {c['resource']}"
        elif kind=='file':
            target=(answers/c['name']).resolve();base=answers.resolve()
            ok=target.is_relative_to(base) and target.is_file();detail=f"answers/{c['name']}"
            if ok:
                text=target.read_text(encoding='utf-8',errors='replace');words=set(text.replace('/',' ').split())
                ok=(all(s in text for s in c.get('contains',[])) and all(w in words for w in c.get('words',[]))
                    and not any(s in text for s in c.get('excludes',[])))
        elif kind=='spread':
            success,out=run('kubectl','-n',namespace,'get','pods','-l',c['selector'],'-o','json')
            pods=json.loads(out).get('items',[]) if success else []
            current=[p for p in pods if not p.get('metadata',{}).get('deletionTimestamp')]
            ok=len(current)==c['count'] and all(is_ready(p) for p in current) and len({p.get('spec',{}).get('nodeName') for p in current})==c['count'];detail='replicas on distinct nodes'
        elif kind=='condition':
            current=get(c['kind'],c['name'])
            ok=current_condition(current,c['condition']);detail=f"{c['kind']}/{c['name']} {c['condition']}"
        elif kind=='route_conditions':
            current=get('HTTPRoute',c['name'])
            ok=any(p.get('parentRef',{}).get('name')==c['gateway']
                   and p.get('parentRef',{}).get('namespace',namespace)==namespace
                   and p.get('controllerName')=='traefik.io/gateway-controller'
                   and all(current_condition({'metadata':current.get('metadata',{}),'status':p},t) for t in ('Accepted','ResolvedRefs'))
                   for p in current.get('status',{}).get('parents',[]))
            detail=f"HTTPRoute/{c['name']} Accepted and ResolvedRefs"
        elif kind=='service_http':
            s=get('Service',c['name']);client=get('Pod',c['pod'])
            entries=s.get('status',{}).get('loadBalancer',{}).get('ingress',[])
            address=next((e.get('ip') for e in entries if e.get('ip')),None) if c.get('external') else s.get('spec',{}).get('clusterIP')
            if is_ready(client) and address:
                success,out=run('kubectl','-n',namespace,'exec',c['pod'],'--','wget','-T','5','-qO-',f'http://{address}')
                ok=success and all(s in out for s in c.get('contains',[]))
            detail=f"HTTP through {'external IP' if c.get('external') else 'Service'} {c['name']}"
        elif kind=='dns_query':
            s=get('Service',c['service']);client=get('Pod',c['pod']);ip=s.get('spec',{}).get('clusterIP')
            if is_ready(client) and ip:
                success,out=run('kubectl','-n',namespace,'exec',c['pod'],'--','nslookup',c['query'],ip)
                ok=success and c['answer'] in out
            detail=f"DNS answer for {c['query']}"
        elif kind=='claim_provisioning':
            pvc=get('PersistentVolumeClaim',c['name']);pv=get('PersistentVolume',pvc.get('spec',{}).get('volumeName','missing'))
            ok=(is_ready(pvc) and pv.get('spec',{}).get('storageClassName')==c['class']
                and pv.get('spec',{}).get('persistentVolumeReclaimPolicy')==c['reclaim']
                and bool(pv.get('spec',{}).get('nodeAffinity')))
            detail='provisioned PV class, reclaim policy and node affinity'
        elif kind=='operator_child':
            app=get('webapps.training.cka.io',c['name']);child=get('Deployment',c['name'])
            ok=(bool(app) and is_ready(child) and child.get('spec',{}).get('replicas')==c['replicas']
                and any(r.get('uid')==app.get('metadata',{}).get('uid') and r.get('kind')=='WebApp' and r.get('controller')
                        for r in child.get('metadata',{}).get('ownerReferences',[]))
                and app.get('status',{}).get('observedGeneration')==app.get('metadata',{}).get('generation')
                and current_condition(app,'Ready'))
            detail=f"WebApp/{c['name']} reconciled owned Deployment"
        elif kind=='min':
            value=value_at(get(c['kind'],c['name']),c['path']);ok=isinstance(value,int) and value>=c['value'];detail=f"{c['kind']}/{c['name']} at least {c['value']}"
        elif kind=='node_file':
            if c['node'] not in ('cka-14d-control-plane','cka-14d-worker','cka-14d-worker2'):raise ValueError('Not a lab node')
            ok,_=run('docker','exec',c['node'],'test','-s',c['path']);detail=f"{c['path']} on {c['node']}"
        elif kind=='blocked':
            client=get('Pod',c['pod']);svc=get('Service',c['host']);ip=svc.get('spec',{}).get('clusterIP')
            # Test the Service IP: a DNS failure must never count as traffic isolation.
            if is_ready(client) and ip and ip!='None':
                success,out=run('kubectl','-n',namespace,'exec',c['pod'],'--','sh','-c',
                                'if wget -T 3 -q -O /dev/null "$1"; then echo reachable; else echo blocked; fi',
                                'check',f'http://{ip}')
                # Exec transport/API failures must fail this check, never mimic a policy denial.
                ok=success and out.strip()=='blocked'
            detail=f"blocked HTTP: {c['pod']} -> {c['host']}"
        else:raise ValueError(f'Unknown workshop check: {kind}')
        if not ok:failures.append(detail)
    return failures


def current_condition(obj,condition):
    """Stale status from an older desired configuration must not pass grading."""
    generation=obj.get('metadata',{}).get('generation')
    return generation is not None and any(c.get('type')==condition and c.get('status')=='True'
        and c.get('observedGeneration')==generation for c in obj.get('status',{}).get('conditions',[]))

def grade_task(task,namespace,run):
    from session_files import answer_root
    day=int(namespace.removeprefix('cka-d').split('-')[0])
    failures=check_task(task,namespace,run,answer_root(day))
    for detail in failures[:4]:print(f'    [DETAIL] {detail}')
    return not failures

def clear_answers(day):
    """Delete the entire workspace, plus old-format day-prefixed evidence."""
    from session_files import clear_workspace
    clear_workspace(day)
    base=(ROOT/'answers').resolve()
    if not base.is_dir():return
    for target in base.glob(f'day{int(day):02d}-*'):
        if target.is_symlink():target.unlink()
        elif target.resolve().is_relative_to(base):
            if target.is_dir():shutil.rmtree(target)
            else:target.unlink()

def seed(day):
    data=load_workshop(day);namespace=data['namespace']
    definition={'apiVersion':'v1','kind':'Namespace','metadata':{'name':namespace,'labels':{'app.kubernetes.io/part-of':'cka-14day-practice','cka-kit/workshop':'true'}}}
    docs=[definition]+[r for task in data['tasks'] for r in task['seed']]
    # Namespace on each object prevents accidental dependence on current context defaults.
    for r in docs[1:]:r['metadata']['namespace']=namespace
    subprocess.run(['kubectl','apply','-f','-'],input=json.dumps({'apiVersion':'v1','kind':'List','items':docs}),text=True,check=True)
    print(f'Multi-step workshops ready in {namespace}. Exercises 6–{len(data["tasks"])+5} use this namespace explicitly (VM-only tasks run separately over SSH).')

if __name__=='__main__':
    from safety import snapshot
    import atexit
    if len(sys.argv)!=3 or sys.argv[1] not in ('seed','end'):sys.exit('Usage: workshops.py seed|end DAY')
    day=int(sys.argv[2]);load_workshop(day)
    config=snapshot(day);os.environ['KUBECONFIG']=config
    atexit.register(lambda:Path(config).unlink(missing_ok=True))
    if sys.argv[1]=='seed':seed(day)
    else:clear_answers(day)
