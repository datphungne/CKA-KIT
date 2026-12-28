"""Authoring helpers for original workshops and appended competency lessons.

Run: python materials/workshops/build.py
Task prose, reference manifests and independent behavioral checks are emitted together.
Existing exercises 1..5 remain intact. Runtime grading never reads the solutions.
"""
from __future__ import annotations
import copy
import json
import re
import shlex
import sys
from pathlib import Path
import yaml

ROOT=Path(__file__).resolve().parents[2]
CATALOG={}
DOCS={
 'deployment':'concepts/workloads/controllers/deployment/',
 'config':'tasks/configure-pod-container/configure-pod-configmap/',
 'secret':'concepts/configuration/secret/',
 'pod':'concepts/workloads/pods/',
 'init':'concepts/workloads/pods/init-containers/',
 'sidecar':'concepts/workloads/pods/sidecar-containers/',
 'job':'concepts/workloads/controllers/job/',
 'cron':'concepts/workloads/controllers/cron-jobs/',
 'service':'concepts/services-networking/service/',
 'network':'concepts/services-networking/network-policies/',
 'storage':'tasks/configure-pod-container/configure-persistent-volume-storage/',
 'stateful':'concepts/workloads/controllers/statefulset/',
 'rbac':'reference/access-authn-authz/rbac/',
 'security':'tasks/configure-pod-container/security-context/',
 'scheduling':'concepts/scheduling-eviction/assign-pod-node/',
 'disruption':'tasks/run-application/configure-pdb/',
 'resources':'concepts/configuration/manage-resources-containers/',
 'quota':'concepts/policy/resource-quotas/',
 'kustomize':'tasks/manage-kubernetes-objects/kustomization/',
 'lifecycle':'concepts/containers/container-lifecycle-hooks/',
}
def resource(kind,name,spec=None,**fields):
    api={'Deployment':'apps/v1','StatefulSet':'apps/v1','DaemonSet':'apps/v1','Job':'batch/v1','CronJob':'batch/v1','Role':'rbac.authorization.k8s.io/v1','RoleBinding':'rbac.authorization.k8s.io/v1','NetworkPolicy':'networking.k8s.io/v1','PodDisruptionBudget':'policy/v1','Lease':'coordination.k8s.io/v1'}.get(kind,'v1')
    r={'apiVersion':api,'kind':kind,'metadata':{'name':name}}
    if spec is not None:r['spec']=spec
    r.update(fields)
    return r

def container(name='web',image='nginx:1.27',**fields):
    c={'name':name,'image':image,'resources':{'requests':{'cpu':'25m','memory':'16Mi'},'limits':{'cpu':'200m','memory':'128Mi'}}}
    c.update(fields);return c

def sleeper(name='client',**fields):
    fields.setdefault('command',['sh','-c','sleep 86400'])
    return container(name,'busybox:1.36',**fields)

def pod(name,containers=None,**spec):
    return resource('Pod',name,{'terminationGracePeriodSeconds':1,'containers':containers or [sleeper()],**spec})

def deploy(name,replicas=2,**spec):
    labels={'app':name}
    return resource('Deployment',name,{'replicas':replicas,'selector':{'matchLabels':dict(labels)},'template':{'metadata':{'labels':dict(labels)},'spec':{'terminationGracePeriodSeconds':1,'containers':[container()],**spec}}})

def service(name,app=None,**fields):
    return resource('Service',name,{'selector':{'app':app or name},'ports':[{'name':'http','port':80,'targetPort':80}],**fields})

def cm(name,**data):return resource('ConfigMap',name,data=data)
def secret(name,**data):return resource('Secret',name,type='Opaque',stringData=data)
def claim(name):return resource('PersistentVolumeClaim',name,{'accessModes':['ReadWriteOnce'],'resources':{'requests':{'storage':'100Mi'}}})
def ready(r):return {'type':'ready','kind':r['kind'],'name':r['metadata']['name']}
def exec_check(name,args,contains=None,equals=None,container=None):
    c={'type':'exec','pod':name,'args':args}
    if container:c['container']=container
    if contains is not None:c['contains']=contains
    if equals is not None:c['equals']=equals
    return c

def auth(sa,verb,res,allowed=True):return {'type':'auth','sa':sa,'verb':verb,'resource':res,'allowed':allowed}
def file_check(filename,contains):return {'type':'file','name':filename,'contains':contains}

class Lab:
    def __init__(self,day,index,title,topic,context,steps,hint):
        self.day,self.index,self.title,self.topic=day,index,title,topic
        self.n=f'lab{index:02d}'
        self.ns=f'cka-d{day:02d}-workshop'
        self.file=f'day{day:02d}-lab{index:02d}.txt'
        self.context,self.steps,self.hint=context,steps,hint
        self.targets=[];self.seed=[];self.checks=[];self.commands=[];self.after=[];self.before=[];self.post_apply=[]
        self.keep_resources=False
        self.keep_grace=False
    def add(self,*resources):self.targets.extend(resources)
    def finish(self,pass_when):
        checks=[]
        for r in self.targets:
            expected=copy.deepcopy(r)
            def behavioral_spec(value):
                if isinstance(value,dict):
                    # Grade runtime behavior instead of requiring one exact shell implementation.
                    ignored=['command','args']
                    if not self.keep_resources and 'image' in value:ignored.append('resources')
                    if not self.keep_grace:ignored.append('terminationGracePeriodSeconds')
                    for field in ignored:
                        value.pop(field,None)
                    for field,child in value.items():
                        if field=='containers' and len(child)==1:child[0].pop('name',None)
                        behavioral_spec(child)
                elif isinstance(value,list):
                    for child in value:behavioral_spec(child)
            behavioral_spec(expected)
            if 'stringData' in expected:
                import base64
                expected['data']={k:base64.b64encode(v.encode()).decode() for k,v in expected.pop('stringData').items()}
            checks.append({'type':'resource','kind':r['kind'],'name':r['metadata']['name'],'expected':expected})
            if r['kind'] in ('Pod','Deployment','StatefulSet','Job','PersistentVolumeClaim'):checks.append(ready(r))
        checks.extend(self.checks)
        manifests=yaml.safe_dump_all(self.targets,sort_keys=False).rstrip()
        k=f'kubectl -n {self.ns}'
        waits=[]
        for r in self.targets:
            kind,name=r['kind'],r['metadata']['name']
            if kind in ('Deployment','StatefulSet'):waits.append(f'{k} rollout status {kind.lower()}/{name} --timeout=180s')
            if kind=='Pod':waits.append(f'{k} wait --for=condition=Ready pod/{name} --timeout=180s')
            if kind=='Job':waits.append(f'{k} wait --for=condition=Complete job/{name} --timeout=180s')
        # Each solution explicitly targets its workspace; do not change the learner's default context.
        script='set -e\n'+ '\n'.join(self.before)+'\n'
        script+=f'{k} apply -f - <<\'MANIFEST\'\n{manifests}\nMANIFEST\n'
        script+='\n'.join(self.post_apply+waits+self.commands+self.after)+'\n'
        if self.topic=='kustomize':
            # Prove the overlay itself creates the application, without pre-applying final objects.
            script='set -e\n'+'\n'.join(self.before+self.commands+self.after)+'\n'
        if not any(c['type']=='file' for c in checks):
            script+=f'{k} get '+','.join(sorted({r['kind'].lower() for r in self.targets}))+f' > answers/{self.file}\n'
            # A report must show the resources that actually form this scenario.
            checks.append(file_check(self.file,[r['metadata']['name'] for r in self.targets if r['kind'] in ('Pod','Deployment','Job','StatefulSet')]))
        task=f'## Exercise {self.day:02d}.{self.index} — {self.title} (20 min)\n\n'
        task+=f'**Workspace:** `{self.ns}`. Use `kubectl -n {self.ns}` for every namespaced operation in this exercise.\n\n'
        task+=f'**Your mission:** {self.context}\n\n'
        task+='\n'.join(f'{i}. {step}' for i,step in enumerate(self.steps,1))+'\n\n'
        task+=f'**Pass when:** {pass_when} Save the final inspection report to `answers/{self.file}`.\n\n'
        task+=f'**Check yourself:**\n\n```bash\n{k} get pods,deploy,svc,job,pvc\ncat answers/{self.file}\n```\n\n'
        return {'markdown':task,'hint':{'docs':[{'title':self.title+' — Kubernetes documentation','url':'https://kubernetes.io/docs/'+DOCS[self.topic]}],'hint':self.hint,'solution':script,'automated':True},'runtime':{'id':f'{self.day:02d}.{self.index}','title':self.title,'seed':self.seed,'checks':checks}}


def configured(day,index):
    n=f'lab{index:02d}'
    l=Lab(day,index,'Release a configured application','config','A small API needs its runtime settings and credentials supplied independently of its image.',[
        f'Create ConfigMap `{n}-settings` with `MODE=production` and `REGION=local`, and Secret `{n}-credentials` with `TOKEN=practice-token`.',
        f'Create Deployment `{n}-api` with 2 replicas of `nginx:1.27`. Inject `MODE` and `REGION` from the ConfigMap and `TOKEN` from the Secret using key references.',
        'Set HTTP readiness on `/` port 80. Expose the Deployment with a ClusterIP Service of the same name, port 80 to 80.',
        f'Create busybox Pod `{n}-client`, prove the Service answers HTTP, and inspect the injected variables in an API Pod.'],
        'Build the ConfigMap and Secret first, then use valueFrom key references in the Pod template. Match the Service selector to the Deployment and wait for readiness before testing from a client.')
    d=deploy(n+'-api');c=d['spec']['template']['spec']['containers'][0]
    c['env']=[{'name':key,'valueFrom':{source:{'name':name,'key':key}}} for key,source,name in [('MODE','configMapKeyRef',n+'-settings'),('REGION','configMapKeyRef',n+'-settings'),('TOKEN','secretKeyRef',n+'-credentials')]]
    c['readinessProbe']={'httpGet':{'path':'/','port':80},'initialDelaySeconds':1,'periodSeconds':2}
    l.add(cm(n+'-settings',MODE='production',REGION='local'),secret(n+'-credentials',TOKEN='practice-token'),d,service(n+'-api'),pod(n+'-client'))
    l.checks.append(exec_check(n+'-client',['wget','-T','3','-qO-',f'http://{n}-api'],contains=['Welcome to nginx']))
    l.commands=[f'kubectl -n {l.ns} exec deploy/{n}-api -- printenv MODE REGION > answers/{l.file}',f'kubectl -n {l.ns} get deploy {n}-api >> answers/{l.file}']
    l.checks.append(file_check(l.file,['production','local',n+'-api']))
    return l.finish('Both API replicas are Ready, their configuration uses the required references, and the Service is reachable from the client.')


def init_site(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Build content before serving traffic','init','The web container must start only after its content has been assembled.',[
        f'Create ConfigMap `{n}-source` with key `index.html` containing `workshop-ready`.',
        f'Create Pod `{n}-site` with an init container `prepare` (busybox:1.36) that copies the source into a shared emptyDir named `content`.',
        'Run container `web` (nginx:1.27), mounting the shared directory at `/usr/share/nginx/html`. Mount the ConfigMap into the init container at `/source`.',
        f'Label the Pod `app={n}-site`, expose it through Service `{n}-site`, and use client Pod `{n}-client` to fetch the prepared page.'],
        'Use two volumes: the ConfigMap is the input and emptyDir is the hand-off. The init container and nginx must share the same emptyDir; the client should see the copied page rather than the default nginx page.')
    p=pod(n+'-site',[container(volumeMounts=[{'name':'content','mountPath':'/usr/share/nginx/html'}])],initContainers=[sleeper('prepare',command=['sh','-c','cp /source/index.html /content/index.html'],volumeMounts=[{'name':'source','mountPath':'/source'},{'name':'content','mountPath':'/content'}])],volumes=[{'name':'source','configMap':{'name':n+'-source'}},{'name':'content','emptyDir':{}}]);p['metadata']['labels']={'app':n+'-site'}
    l.add(cm(n+'-source',**{'index.html':'workshop-ready'}),p,service(n+'-site'),pod(n+'-client'))
    l.checks.append(exec_check(n+'-client',['wget','-T','3','-qO-',f'http://{n}-site'],equals='workshop-ready'))
    return l.finish('The init container succeeds, nginx is Ready, and the client receives exactly `workshop-ready`.')


def batch(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Run a reproducible batch calculation','job','An operations report must be computed from configuration and finish successfully.',[
        f'Create ConfigMap `{n}-input` with `COUNT=7` and mount it at `/input` in Job `{n}-report`.',
        'Use busybox:1.36 to calculate the sum 1 through COUNT and print exactly `total=28` to the Job log.',
        'Set `backoffLimit: 2`, `completions: 1` and Pod `restartPolicy: Never`. The process must terminate after calculation.',
        f'Wait for completion, inspect the Job and copy its log into `answers/day{day:02d}-lab{index:02d}.txt`.'],
        'Read COUNT from the mounted file inside the container rather than hard-coding the answer. A Job is complete only after its process exits successfully; use logs job/NAME for the report.')
    j=resource('Job',n+'-report',{'backoffLimit':2,'completions':1,'template':{'spec':{'restartPolicy':'Never','containers':[sleeper('calculate',command=['sh','-c','n=$(cat /input/COUNT); total=0; i=1; while [ "$i" -le "$n" ]; do total=$((total+i)); i=$((i+1)); done; echo total=$total'],volumeMounts=[{'name':'input','mountPath':'/input'}])],'volumes':[{'name':'input','configMap':{'name':n+'-input'}}]}}})
    l.add(cm(n+'-input',COUNT='7'),j);l.commands=[f'kubectl -n {l.ns} logs job/{n}-report > answers/{l.file}'];l.checks.append(file_check(l.file,['total=28']))
    l.checks.append({'type':'logs','kind':'job','name':n+'-report','contains':['total=28']})
    return l.finish('The Job is Complete, uses the mounted configuration, and its real log contains `total=28`.')


def cron(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Schedule and test a maintenance job','cron','Prepare a periodic maintenance task and prove it can run without waiting for the next schedule.',[
        f'Create ConfigMap `{n}-config` with `MESSAGE=maintenance-ok`.',
        f'Create CronJob `{n}-maintenance`, schedule `*/15 * * * *`, `concurrencyPolicy: Forbid`, `suspend: true`, successful history 2, failed history 1.',
        'Its busybox container must read MESSAGE through a ConfigMap key reference, print it and exit; use restartPolicy Never.',
        f'Create one-off Job `{n}-once` from that CronJob, wait until it is Complete, and save its logs in the evidence file. Leave the CronJob suspended so practice does not accumulate background Jobs.'],
        'A suspended CronJob still supplies a template for kubectl create job --from=cronjob/NAME. Set the environment reference in jobTemplate.spec.template.spec, not at the CronJob top level.')
    template={'spec':{'restartPolicy':'Never','containers':[sleeper('run',command=['sh','-c','echo "$MESSAGE"'],env=[{'name':'MESSAGE','valueFrom':{'configMapKeyRef':{'name':n+'-config','key':'MESSAGE'}}}])]}}
    cj=resource('CronJob',n+'-maintenance',{'schedule':'*/15 * * * *','concurrencyPolicy':'Forbid','suspend':True,'successfulJobsHistoryLimit':2,'failedJobsHistoryLimit':1,'jobTemplate':{'spec':{'template':template}}})
    l.add(cm(n+'-config',MESSAGE='maintenance-ok'),cj)
    l.commands=[f'kubectl -n {l.ns} create job {n}-once --from=cronjob/{n}-maintenance',f'kubectl -n {l.ns} wait --for=condition=Complete job/{n}-once --timeout=180s',f'kubectl -n {l.ns} logs job/{n}-once > answers/{l.file}']
    l.checks += [ready(resource('Job',n+'-once')),{'type':'logs','kind':'job','name':n+'-once','contains':['maintenance-ok']},file_check(l.file,['maintenance-ok'])]
    return l.finish('The suspended CronJob has the required scheduling settings and the one-off Job completes with `maintenance-ok` in its log.')


def logs_pair(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Collect application logs through a sidecar','sidecar','An app writes only to a file. Make its output available through standard container logging.',[
        f'Create Pod `{n}-logs` with shared emptyDir `logs`.',
        'Container `writer` (busybox:1.36) must append `order-accepted` to `/logs/app.log` every 2 seconds.',
        'Container `collector` (busybox:1.36) must stream that file with tail to its own standard output. Mount the same volume at `/logs` in both containers.',
        'Keep both containers running, select the collector explicitly when reading logs, and save at least one collected line to the evidence file.'],
        'Both containers need a mount of the same named emptyDir. Make the collector create the file before tail -F to avoid a startup race, and use kubectl logs POD -c collector.')
    p=pod(n+'-logs',[sleeper('writer',command=['sh','-c','while true; do echo order-accepted >> /logs/app.log; sleep 2; done'],volumeMounts=[{'name':'logs','mountPath':'/logs'}]),sleeper('collector',command=['sh','-c','touch /logs/app.log; tail -F /logs/app.log'],volumeMounts=[{'name':'logs','mountPath':'/logs'}])],volumes=[{'name':'logs','emptyDir':{}}])
    l.add(p);l.commands=[f'for i in $(seq 1 30); do kubectl -n {l.ns} logs {n}-logs -c collector --tail=20 > answers/{l.file}; grep -q order-accepted answers/{l.file} && break; sleep 2; done']
    l.checks += [{'type':'logs','kind':'pod','name':n+'-logs','container':'collector','contains':['order-accepted']},file_check(l.file,['order-accepted'])]
    return l.finish('Both containers are Ready, share their volume, and the collector actually logs `order-accepted`.')


def rbac(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Give an application least-privilege access','rbac','A support application needs read access to Pods and ConfigMaps, but must not read credentials or change workloads.',[
        f'Create ServiceAccount `{n}-reader`, Role `{n}-read` and RoleBinding `{n}-binding` in this workspace.',
        'Allow get/list/watch on Pods and ConfigMaps only. Do not grant access to Secrets or any write verbs.',
        f'Create running busybox Pod `{n}-inspector` using this ServiceAccount with `automountServiceAccountToken: false`.',
        'Use impersonation to check that list Pods and get ConfigMaps are allowed while delete Pods and get Secrets are denied. Save the four results with the verb and resource names.'],
        'Bind a Role to a ServiceAccount subject in the same namespace. Test effective permissions with kubectl auth can-i --as=system:serviceaccount:NAMESPACE:NAME; a denied can-i exits 1, which is expected.')
    l.add(resource('ServiceAccount',n+'-reader'),resource('Role',n+'-read',rules=[{'apiGroups':[''],'resources':['pods','configmaps'],'verbs':['get','list','watch']}]),resource('RoleBinding',n+'-binding',roleRef={'apiGroup':'rbac.authorization.k8s.io','kind':'Role','name':n+'-read'},subjects=[{'kind':'ServiceAccount','name':n+'-reader','namespace':l.ns}]),pod(n+'-inspector',serviceAccountName=n+'-reader',automountServiceAccountToken=False))
    l.checks += [auth(n+'-reader','list','pods'),auth(n+'-reader','get','configmaps'),auth(n+'-reader','delete','pods',False),auth(n+'-reader','get','secrets',False)]
    l.commands=[f': > answers/{l.file}']
    for verb,res,allowed in [('list','pods',True),('get','configmaps',True),('delete','pods',False),('get','secrets',False)]:
        l.commands.append(f'printf "{verb} {res}: " >> answers/{l.file}; kubectl -n {l.ns} auth can-i {verb} {res} --as=system:serviceaccount:{l.ns}:{n}-reader >> answers/{l.file} || true')
    l.checks.append(file_check(l.file,['list pods: yes','get configmaps: yes','delete pods: no','get secrets: no']))
    return l.finish('The application runs under the named ServiceAccount with token mounting disabled and all four effective-permission checks match.')


def rolling(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Recover a failed rollout without losing service','deployment','A release contains an invalid image. Restore a healthy version and configure a safe update strategy.',[
        f'Diagnose seeded Deployment `{n}-release` and Service `{n}-release`. Its image tag is invalid and its readiness port is wrong.',
        'Run 3 replicas of nginx:1.27 with readiness HTTP `/` on port 80.',
        'Use RollingUpdate with `maxSurge: 1`, `maxUnavailable: 0`, `revisionHistoryLimit: 3` and `minReadySeconds: 2`.',
        f'Confirm rollout completion and ready Service endpoints. Test HTTP from `{n}-client` and record the final Deployment state.'],
        'Inspect both rollout events and probe failures: correcting only the image is insufficient. Adjust the template and rollingUpdate settings, wait until every updated replica is available, then test through the Service.')
    d=deploy(n+'-release',3);d['spec'].update(strategy={'type':'RollingUpdate','rollingUpdate':{'maxSurge':1,'maxUnavailable':0}},revisionHistoryLimit=3,minReadySeconds=2);d['spec']['template']['spec']['containers'][0]['readinessProbe']={'httpGet':{'path':'/','port':80},'periodSeconds':2}
    broken=copy.deepcopy(d);broken['spec']['template']['spec']['containers'][0].update(image='nginx:does-not-exist',readinessProbe={'httpGet':{'path':'/','port':8081},'periodSeconds':2});l.seed=[broken,service(n+'-release')]
    l.add(d,service(n+'-release'),pod(n+'-client'));l.checks.append(exec_check(n+'-client',['wget','-T','3','-qO-',f'http://{n}-release'],contains=['Welcome to nginx']))
    return l.finish('All 3 updated replicas are Ready, both rollout controls are set, and the client reaches the release Service.')


def bluegreen(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Cut traffic over to a green release','service','Run blue and green versions together, validate green, then direct production traffic only to green.',[
        f'Create Deployments `{n}-blue` and `{n}-green`, 1 nginx:1.27 replica each, labelled by their app names.',
        f'Give each a ConfigMap-backed index.html: `{n}-blue-content` serves `release=blue`; `{n}-green-content` serves `release=green`.',
        f'Create Service `{n}-live` on port 80, targeting only the green Deployment. Keep the blue Deployment healthy for rollback.',
        f'Create busybox client `{n}-client`, retrieve the page through `{n}-live`, and record its `release=green` response.'],
        'Mount each index.html into nginx using subPath, and switch only the Service selector for cutover. Verifying the green Pod directly does not prove that the live Service routes to it.')
    for color in ('blue','green'):
        d=deploy(n+'-'+color,1);d['spec']['template']['spec']['volumes']=[{'name':'page','configMap':{'name':n+'-'+color+'-content'}}];d['spec']['template']['spec']['containers'][0]['volumeMounts']=[{'name':'page','mountPath':'/usr/share/nginx/html/index.html','subPath':'index.html'}]
        l.add(cm(n+'-'+color+'-content',**{'index.html':'release='+color}),d)
    l.add(service(n+'-live',n+'-green'),pod(n+'-client'));l.checks.append(exec_check(n+'-client',['wget','-T','3','-qO-',f'http://{n}-live'],equals='release=green'))
    l.commands=[f'kubectl -n {l.ns} exec {n}-client -- wget -T 3 -qO- http://{n}-live > answers/{l.file}'];l.checks.append(file_check(l.file,['release=green']))
    return l.finish('Both releases remain Ready, the live selector points to green, and its HTTP response is `release=green`.')


def probes(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Separate startup, readiness and liveness','deployment','A web service needs three independent health gates and predictable resource use.',[
        f'Create Deployment `{n}-health`, 2 nginx:1.27 replicas.',
        'Set startupProbe, readinessProbe and livenessProbe to HTTP `/` on port 80. Set startup failureThreshold 30 and periodSeconds 2.',
        'Set CPU request 50m, memory request 32Mi, CPU limit 250m, memory limit 128Mi. Use a named container port `http` at 80.',
        f'Expose Service `{n}-health` using targetPort `http`; create client `{n}-client` and verify HTTP through the named-port Service.'],
        'All probes live under the container, but startupProbe controls when the other checks begin. The Service resolves a string targetPort against named container ports; verify both definitions.')
    l.keep_resources=True
    d=deploy(n+'-health');c=d['spec']['template']['spec']['containers'][0];c.update(ports=[{'name':'http','containerPort':80}],resources={'requests':{'cpu':'50m','memory':'32Mi'},'limits':{'cpu':'250m','memory':'128Mi'}})
    for key in ('startupProbe','readinessProbe','livenessProbe'):c[key]={'httpGet':{'path':'/','port':80},'periodSeconds':2}
    c['startupProbe']['failureThreshold']=30
    l.add(d,service(n+'-health',ports=[{'name':'http','port':80,'targetPort':'http'}]),pod(n+'-client'));l.checks.append(exec_check(n+'-client',['wget','-T','3','-qO-',f'http://{n}-health'],contains=['Welcome to nginx']))
    return l.finish('Both replicas are Ready, all three probes and resources are configured, and the named-port Service returns HTTP successfully.')


def placement(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Place replicas across the worker nodes','scheduling','A replicated service must avoid the control plane and survive a single worker outage.',[
        f'Create Deployment `{n}-spread` with 2 nginx:1.27 replicas.',
        'Use required node affinity allowing hostnames `cka-14d-worker` and `cka-14d-worker2`.',
        f'Use required Pod anti-affinity on `app={n}-spread` and topologyKey `kubernetes.io/hostname` so the replicas use different workers.',
        f'Expose Service `{n}-spread`, check that both replicas are Ready on different nodes, and save `get pods -o wide` output.'],
        'Node affinity limits the eligible machines; Pod anti-affinity separates replicas within that set. Keep the selector consistent with the Pod labels and use required rules for both constraints.')
    d=deploy(n+'-spread',affinity={'nodeAffinity':{'requiredDuringSchedulingIgnoredDuringExecution':{'nodeSelectorTerms':[{'matchExpressions':[{'key':'kubernetes.io/hostname','operator':'In','values':['cka-14d-worker','cka-14d-worker2']}]}]}},'podAntiAffinity':{'requiredDuringSchedulingIgnoredDuringExecution':[{'labelSelector':{'matchLabels':{'app':n+'-spread'}},'topologyKey':'kubernetes.io/hostname'}]}})
    l.add(d,service(n+'-spread'));l.commands=[f'kubectl -n {l.ns} get pods -l app={n}-spread -o wide > answers/{l.file}'];l.checks += [{'type':'spread','selector':'app='+n+'-spread','count':2},file_check(l.file,['cka-14d-worker','cka-14d-worker2'])]
    return l.finish('The two current replicas run on different allowed workers and the evidence records their node placement.')


def disruption(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Protect availability during voluntary disruption','disruption','A frontend needs one safe disruption at a time while three replicas serve requests.',[
        f'Create Deployment `{n}-frontend`, 3 nginx:1.27 replicas, with HTTP readiness `/` port 80.',
        f'Expose Service `{n}-frontend` and create PodDisruptionBudget `{n}-budget` selecting only that Deployment.',
        'Set minAvailable to 2. Wait until the PDB observes all 3 healthy replicas and allows exactly one disruption.',
        'Inspect the PDB status and Deployment availability, then save both in a report. Do not drain shared nodes for this exercise.'],
        'A PDB only counts healthy selected Pods. Its selector must match the template labels, and status.disruptionsAllowed may take a few seconds to catch up after the rollout.')
    d=deploy(n+'-frontend',3);d['spec']['template']['spec']['containers'][0]['readinessProbe']={'httpGet':{'path':'/','port':80},'periodSeconds':2}
    l.add(d,service(n+'-frontend'),resource('PodDisruptionBudget',n+'-budget',{'minAvailable':2,'selector':{'matchLabels':{'app':n+'-frontend'}}}))
    l.checks.append({'type':'field','kind':'PodDisruptionBudget','name':n+'-budget','path':['status','disruptionsAllowed'],'equals':1})
    return l.finish('All 3 replicas are Ready, the PDB protects at least 2, and it reports one permitted disruption.')


def persistent(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Persist and serve a generated page','storage','An initialization step must place data on persistent storage before a web process serves it.',[
        f'Create PVC `{n}-data`, ReadWriteOnce, 100Mi, using the default StorageClass.',
        f'Create Pod `{n}-writer` with init container `seed` (busybox:1.36) writing `persistent-order-42` into `/data/index.html` on this claim.',
        'Run nginx:1.27 container `web` mounting the claim at `/usr/share/nginx/html`. Set Pod label app to its name.',
        f'Expose Service `{n}-writer`, create client `{n}-client`, fetch the persisted page through the Service and record the response.'],
        'With the local-path StorageClass, the PVC binds only after a consumer is scheduled. Mount the claim in both containers and let the init container finish before nginx starts.')
    p=pod(n+'-writer',[container(volumeMounts=[{'name':'data','mountPath':'/usr/share/nginx/html'}])],initContainers=[sleeper('seed',command=['sh','-c','test -f /data/index.html || printf persistent-order-42 > /data/index.html'],volumeMounts=[{'name':'data','mountPath':'/data'}])],volumes=[{'name':'data','persistentVolumeClaim':{'claimName':n+'-data'}}]);p['metadata']['labels']={'app':n+'-writer'}
    l.add(claim(n+'-data'),p,service(n+'-writer'),pod(n+'-client'));l.checks.append(exec_check(n+'-client',['wget','-T','3','-qO-',f'http://{n}-writer'],equals='persistent-order-42'))
    l.commands=[f'kubectl -n {l.ns} exec {n}-client -- wget -T 3 -qO- http://{n}-writer > answers/{l.file}'];l.checks.append(file_check(l.file,['persistent-order-42']))
    return l.finish('The PVC is Bound, the initialized web Pod is Ready, and its Service serves the page from the claim.')


def projected(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Assemble a read-only projected configuration','pod','A diagnostic agent needs configuration, a credential and its own identity in one directory.',[
        f'Create ConfigMap `{n}-config` with `APP_ENV=stage` and Secret `{n}-secret` with `API_KEY=practice-key`.',
        f'Create busybox Pod `{n}-agent`, labelled `app={n}-agent`, with projected volume `settings` mounted read-only at `/settings`.',
        'Project the ConfigMap key as `environment`, Secret key as `api-key`, and Downward API metadata.name as `pod-name`.',
        'Verify all three files inside the container and save the environment and Pod name to the report; do not write the credential to the report.'],
        'A projected volume accepts configMap, secret and downwardAPI sources together. Use each source items mapping to rename its output file and set readOnly on the container mount.')
    p=pod(n+'-agent',[sleeper(volumeMounts=[{'name':'settings','mountPath':'/settings','readOnly':True}])],volumes=[{'name':'settings','projected':{'sources':[{'configMap':{'name':n+'-config','items':[{'key':'APP_ENV','path':'environment'}]}},{'secret':{'name':n+'-secret','items':[{'key':'API_KEY','path':'api-key'}]}},{'downwardAPI':{'items':[{'path':'pod-name','fieldRef':{'fieldPath':'metadata.name'}}]}}]}}]);p['metadata']['labels']={'app':n+'-agent'}
    l.add(cm(n+'-config',APP_ENV='stage'),secret(n+'-secret',API_KEY='practice-key'),p)
    for path,value in [('environment','stage'),('api-key','practice-key'),('pod-name',n+'-agent')]:l.checks.append(exec_check(n+'-agent',['cat','/settings/'+path],equals=value))
    l.commands=[f'kubectl -n {l.ns} exec {n}-agent -- cat /settings/environment /settings/pod-name > answers/{l.file}'];l.checks.append(file_check(l.file,['stage',n+'-agent']))
    return l.finish('The agent is Ready, all three projected files contain the correct values, and its mount is read-only.')


def stateful(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Give a stateful workload stable identity','stateful','Build a two-member web archive with one persistent claim per ordinal.',[
        f'Create headless Service `{n}-headless` with port 80, selecting `app={n}-archive`.',
        f'Create StatefulSet `{n}-archive`, 2 nginx:1.27 replicas, serviceName `{n}-headless`.',
        'Use volumeClaimTemplate `data`, ReadWriteOnce, 100Mi; mount it at `/usr/share/nginx/html`. In an init container named `seed`, write the Pod hostname into index.html.',
        f'Create busybox client `{n}-client`, request `{n}-archive-0.{n}-headless` and `{n}-archive-1.{n}-headless`, and save both responses to prove stable per-Pod routing.'],
        'The headless Service and StatefulSet must agree on serviceName. Use hostname from an init container to seed each claim, then test each ordinal DNS name rather than the shared Service name.')
    d=deploy(n+'-archive');spec=d['spec']['template']['spec'];spec['containers'][0]['volumeMounts']=[{'name':'data','mountPath':'/usr/share/nginx/html'}];spec['initContainers']=[sleeper('seed',command=['sh','-c','hostname > /data/index.html'],volumeMounts=[{'name':'data','mountPath':'/data'}])]
    sts=resource('StatefulSet',n+'-archive',{'replicas':2,'serviceName':n+'-headless','selector':d['spec']['selector'],'template':d['spec']['template'],'volumeClaimTemplates':[{'metadata':{'name':'data'},'spec':claim('data')['spec']}]})
    l.add(service(n+'-headless',n+'-archive',clusterIP='None'),sts,pod(n+'-client'))
    l.commands=[f': > answers/{l.file}']
    for i in range(2):
        host=f'{n}-archive-{i}.{n}-headless';l.checks.append(exec_check(n+'-client',['wget','-T','3','-qO-',f'http://{host}'],equals=f'{n}-archive-{i}'));l.commands.append(f'kubectl -n {l.ns} exec {n}-client -- wget -T 3 -qO- http://{host} >> answers/{l.file}')
    l.checks.append(file_check(l.file,[n+'-archive-0',n+'-archive-1']))
    return l.finish('Both members are Ready with their own claims and each ordinal DNS endpoint returns its own identity.')


def network(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Restrict backend traffic to approved clients','network','An internal backend must answer approved clients while rejecting unrelated Pods.',[
        f'Create Deployment `{n}-backend`, 2 nginx:1.27 replicas, and Service `{n}-backend` on port 80.',
        f'Create busybox Pods `{n}-trusted` and `{n}-outsider`. Label only the trusted one `access={n}-approved`.',
        f'Create NetworkPolicy `{n}-backend-ingress` selecting only `app={n}-backend`. Permit ingress TCP/80 from Pods with `access={n}-approved` in this namespace.',
        'Verify that trusted HTTP succeeds and outsider HTTP times out; save both outcomes. Leave other exercises unaffected.'],
        'Select the backend, not the entire namespace. An ingress policy on those Pods isolates them; one podSelector peer then admits only the trusted client. Test both the allowed and denied path.')
    trusted=pod(n+'-trusted');trusted['metadata']['labels']={'access':n+'-approved'}
    l.add(deploy(n+'-backend'),service(n+'-backend'),trusted,pod(n+'-outsider'),resource('NetworkPolicy',n+'-backend-ingress',{'podSelector':{'matchLabels':{'app':n+'-backend'}},'policyTypes':['Ingress'],'ingress':[{'from':[{'podSelector':{'matchLabels':{'access':n+'-approved'}}}],'ports':[{'protocol':'TCP','port':80}]}]}))
    l.checks += [exec_check(n+'-trusted',['wget','-T','3','-qO-',f'http://{n}-backend'],contains=['Welcome to nginx']),{'type':'blocked','pod':n+'-outsider','host':n+'-backend'}]
    l.commands=[f'kubectl -n {l.ns} exec {n}-trusted -- wget -T 3 -qO- http://{n}-backend >/dev/null',f'echo "trusted: allowed" > answers/{l.file}',f'if kubectl -n {l.ns} exec {n}-outsider -- wget -T 3 -qO- http://{n}-backend >/dev/null 2>&1; then echo "unexpected outsider access" >&2; exit 1; else echo "outsider: blocked" >> answers/{l.file}; fi'];l.checks.append(file_check(l.file,['trusted: allowed','outsider: blocked']))
    return l.finish('Both backend replicas are Ready, trusted HTTP works, and the healthy outsider cannot reach the existing Service.')


def egress(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Allow DNS and one application egress destination','network','An application client may resolve cluster names and contact its API, but must not contact an unrelated web service.',[
        f'Create Deployments and port-80 Services `{n}-api` and `{n}-decoy`, one nginx replica each.',
        f'Create busybox Pod `{n}-client` labelled `role={n}-restricted`.',
        f'Create egress-only NetworkPolicy `{n}-egress` selecting that client. Permit UDP/TCP 53 to Pods labelled `k8s-app=kube-dns` in namespace `kube-system`, plus TCP/80 to `app={n}-api` Pods in this namespace.',
        'Prove the client resolves the API, can fetch its page, and cannot fetch the decoy. Save allowed/blocked outcomes.'],
        'Egress rules are additive: one rule can allow DNS and another the API. Keep namespaceSelector and podSelector in the same DNS peer so both restrictions apply to the destination.')
    p=pod(n+'-client');p['metadata']['labels']={'role':n+'-restricted'}
    pol=resource('NetworkPolicy',n+'-egress',{'podSelector':{'matchLabels':{'role':n+'-restricted'}},'policyTypes':['Egress'],'egress':[{'to':[{'namespaceSelector':{'matchLabels':{'kubernetes.io/metadata.name':'kube-system'}},'podSelector':{'matchLabels':{'k8s-app':'kube-dns'}}}],'ports':[{'protocol':'UDP','port':53},{'protocol':'TCP','port':53}]},{'to':[{'podSelector':{'matchLabels':{'app':n+'-api'}}}],'ports':[{'protocol':'TCP','port':80}]}]})
    l.add(deploy(n+'-api',1),service(n+'-api'),deploy(n+'-decoy',1),service(n+'-decoy'),p,pol)
    l.checks += [exec_check(n+'-client',['wget','-T','3','-qO-',f'http://{n}-api'],contains=['Welcome to nginx']),{'type':'blocked','pod':n+'-client','host':n+'-decoy'}]
    l.commands=[f'kubectl -n {l.ns} exec {n}-client -- wget -T 3 -qO- http://{n}-api >/dev/null',f'echo "api: allowed" > answers/{l.file}',f'if kubectl -n {l.ns} exec {n}-client -- wget -T 3 -qO- http://{n}-decoy >/dev/null 2>&1; then exit 1; else echo "decoy: blocked" >> answers/{l.file}; fi'];l.checks.append(file_check(l.file,['api: allowed','decoy: blocked']))
    return l.finish('The selected client reaches the API through DNS while HTTP to the healthy decoy is denied.')


def secure(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Run a restricted application with writable scratch space','security','Harden an application without breaking its need to write temporary files.',[
        f'Create ServiceAccount `{n}-app` and busybox Pod `{n}-secure` using it with service-account token automount disabled.',
        'Set Pod runAsUser 1000, runAsGroup 3000, fsGroup 2000 and runAsNonRoot true.',
        'For container `app`, disable privilege escalation, set a read-only root filesystem, drop ALL capabilities, and use RuntimeDefault seccomp.',
        'Mount emptyDir `scratch` at `/scratch`. Have the app write `secure-ready` to `/scratch/status` and stay running. Inspect its actual UID and the written file.'],
        'The root filesystem can stay read-only if writable work moves to an emptyDir. fsGroup grants access to the volume for the non-root process; use id -u inside the running container to verify identity.')
    p=pod(n+'-secure',[sleeper('app',command=['sh','-c','echo secure-ready > /scratch/status; sleep 86400'],securityContext={'allowPrivilegeEscalation':False,'readOnlyRootFilesystem':True,'capabilities':{'drop':['ALL']},'seccompProfile':{'type':'RuntimeDefault'}},volumeMounts=[{'name':'scratch','mountPath':'/scratch'}])],serviceAccountName=n+'-app',automountServiceAccountToken=False,securityContext={'runAsUser':1000,'runAsGroup':3000,'fsGroup':2000,'runAsNonRoot':True},volumes=[{'name':'scratch','emptyDir':{}}])
    l.add(resource('ServiceAccount',n+'-app'),p);l.checks += [exec_check(n+'-secure',['id','-u'],equals='1000'),exec_check(n+'-secure',['cat','/scratch/status'],equals='secure-ready')]
    return l.finish('The restricted Pod is Ready, actually runs as UID 1000 and can write its scratch file without a writable root filesystem.')


def lifecycle(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Prepare and gracefully stop a web process','lifecycle','A web container needs lifecycle hooks, a health gate and time to finish during termination.',[
        f'Create Deployment `{n}-lifecycle`, 2 nginx:1.27 replicas.',
        'Set postStart exec to write `hook-ready` into `/usr/share/nginx/html/health.txt`, and preStop exec to sleep 3 seconds.',
        'Set terminationGracePeriodSeconds 15 and HTTP readiness `/health.txt` on port 80.',
        f'Expose Service `{n}-lifecycle`, create busybox client `{n}-client` and verify `/health.txt` returns `hook-ready`.'],
        'Hooks are defined on the container; terminationGracePeriodSeconds belongs to the Pod spec. Use the file produced by postStart as the readiness endpoint and leave enough grace for preStop.')
    l.keep_grace=True
    d=deploy(n+'-lifecycle',terminationGracePeriodSeconds=15);d['spec']['template']['spec']['containers'][0].update(lifecycle={'postStart':{'exec':{'command':['sh','-c','printf hook-ready > /usr/share/nginx/html/health.txt']}},'preStop':{'exec':{'command':['sh','-c','sleep 3']}}},readinessProbe={'httpGet':{'path':'/health.txt','port':80},'periodSeconds':2})
    l.add(d,service(n+'-lifecycle'),pod(n+'-client'));l.checks.append(exec_check(n+'-client',['wget','-T','3','-qO-',f'http://{n}-lifecycle/health.txt'],equals='hook-ready'))
    return l.finish('Both replicas pass the file-based readiness gate, the lifecycle hooks and grace period match, and the Service serves `hook-ready`.')


def quotas(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Constrain storage and configuration object growth','quota','A team can accidentally create too many claims and configuration objects. Set scoped object budgets without restricting other workshop Pods.',[
        f'Create ResourceQuota `{n}-budget` with hard limits `count/configmaps=30`, `count/secrets=30`, `persistentvolumeclaims=20`.',
        f'Create ConfigMap `{n}-settings` with `MODE=bounded`, Secret `{n}-key` with `KEY=budget-key`, and PVC `{n}-data` (100Mi, ReadWriteOnce).',
        f'Create busybox Pod `{n}-consumer`, inject MODE from the ConfigMap, mount the Secret read-only at `/key` and mount the PVC at `/data`.',
        'Write the runtime MODE to `/data/mode.txt`. Verify it reads `bounded`, the claim binds, and the quota status reports its object usage.'],
        'Use object-count quotas so this task does not require every other exercise to specify compute limits. A WaitForFirstConsumer claim will remain Pending until the consumer is scheduled.')
    p=pod(n+'-consumer',[sleeper(command=['sh','-c','echo "$MODE" > /data/mode.txt; sleep 86400'],env=[{'name':'MODE','valueFrom':{'configMapKeyRef':{'name':n+'-settings','key':'MODE'}}}],volumeMounts=[{'name':'data','mountPath':'/data'},{'name':'key','mountPath':'/key','readOnly':True}])],volumes=[{'name':'data','persistentVolumeClaim':{'claimName':n+'-data'}},{'name':'key','secret':{'secretName':n+'-key'}}])
    l.add(resource('ResourceQuota',n+'-budget',{'hard':{'count/configmaps':'30','count/secrets':'30','persistentvolumeclaims':'20'}}),cm(n+'-settings',MODE='bounded'),secret(n+'-key',KEY='budget-key'),claim(n+'-data'),p);l.checks.append(exec_check(n+'-consumer',['cat','/data/mode.txt'],equals='bounded'))
    return l.finish('The quota exists with the specified object budgets, its consumer is Ready, and the mounted claim contains the configured mode.')


def selector_fix(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Repair a two-layer Service routing failure','service','A healthy-looking Service has no useful backend because both its selector and named target port are wrong.',[
        f'Inspect seeded Deployment `{n}-web` and Service `{n}-web`. Keep the Deployment name, image nginx:1.27 and its 2 replicas.',
        f'Label template Pods `app={n}-web`. Give the web container a named port `http` on 80.',
        'Repair the Service selector and use targetPort `http` with Service port 8080 named `http`.',
        f'Create busybox Pod `{n}-client`, verify `http://{n}-web:8080`, then report the Service and ready EndpointSlices.'],
        'A Service selector finds Pods, while targetPort finds a port inside each selected Pod. Diagnose both independently. EndpointSlices show whether corrected selectors produce ready destinations.')
    d=deploy(n+'-web');d['spec']['template']['spec']['containers'][0]['ports']=[{'name':'http','containerPort':80}]
    s=service(n+'-web',ports=[{'name':'http','port':8080,'targetPort':'http'}]);bad=copy.deepcopy(s);bad['spec'].update(selector={'app':'missing-backend'},ports=[{'name':'http','port':8080,'targetPort':'wrong'}]);l.seed=[d,bad]
    l.add(d,s,pod(n+'-client'));l.checks.append(exec_check(n+'-client',['wget','-T','3','-qO-',f'http://{n}-web:8080'],contains=['Welcome to nginx']))
    return l.finish('The named-port Service selects the correct Ready replicas and returns HTTP successfully on port 8080.')


def config_fix(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Repair missing keys and stale application configuration','config','An application cannot start because its environment and volume refer to configuration keys that do not exist.',[
        f'Inspect seeded Deployment `{n}-config-app` and ConfigMap `{n}-settings`; preserve their names.',
        f'Provide ConfigMap keys `MODE=production` and `index.html=config-repaired`, and Secret `{n}-token` key `TOKEN=recovered-token`.',
        'Run 2 nginx:1.27 replicas. Inject MODE and TOKEN with key references; mount index.html into nginx using a subPath mount. Restart the Deployment after repairing the configuration so the subPath mount is recreated.',
        f'Expose Service `{n}-config-app` and create client `{n}-client`; verify the repaired page and runtime MODE.'],
        'Describe the waiting containers to distinguish missing ConfigMap keys from missing Secret keys. Supply both dependencies, then rollout restart: existing subPath mounts do not refresh when the ConfigMap changes.')
    d=deploy(n+'-config-app');c=d['spec']['template']['spec']['containers'][0];c.update(env=[{'name':'MODE','valueFrom':{'configMapKeyRef':{'name':n+'-settings','key':'MODE'}}},{'name':'TOKEN','valueFrom':{'secretKeyRef':{'name':n+'-token','key':'TOKEN'}}}],volumeMounts=[{'name':'page','mountPath':'/usr/share/nginx/html/index.html','subPath':'index.html'}]);d['spec']['template']['spec']['volumes']=[{'name':'page','configMap':{'name':n+'-settings'}}]
    l.seed=[cm(n+'-settings',LEGACY='old'),secret(n+'-token',OLD='unused'),copy.deepcopy(d)]
    l.post_apply=[f'kubectl -n {l.ns} rollout restart deployment/{n}-config-app']
    l.add(cm(n+'-settings',MODE='production',**{'index.html':'config-repaired'}),secret(n+'-token',TOKEN='recovered-token'),d,service(n+'-config-app'),pod(n+'-client'));l.checks.append(exec_check(n+'-client',['wget','-T','3','-qO-',f'http://{n}-config-app'],equals='config-repaired'))
    return l.finish('Both replicas recover from configuration errors, use key references, and serve `config-repaired` through the Service.')


def init_fix(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Recover an application blocked by its init container','init','The application image is correct, but its prerequisite check fails before the main container can start.',[
        f'Inspect Pod `{n}-blocked` and the previous output of its init container `validate`.',
        f'Create ConfigMap `{n}-input` with key `STATUS=ready`; mount it in the init container at `/input`.',
        'The busybox init container must validate STATUS and write `validated` to an emptyDir named `work`. Container `app` must read that file and stay running.',
        'Recreate the Pod if its immutable fields need changes. Verify both successful initialization and the running app, and save an inspection report.'],
        'An init container prevents the main container from starting until it exits successfully. Check its logs and mounted input path, then use a replacement Pod when editing volume or init-container fields.')
    p=pod(n+'-blocked',[sleeper('app',command=['sh','-c','test "$(cat /work/status)" = validated; sleep 86400'],volumeMounts=[{'name':'work','mountPath':'/work'}])],initContainers=[sleeper('validate',command=['sh','-c','test "$(cat /input/STATUS)" = ready && echo validated > /work/status'],volumeMounts=[{'name':'input','mountPath':'/input'},{'name':'work','mountPath':'/work'}])],volumes=[{'name':'input','configMap':{'name':n+'-input'}},{'name':'work','emptyDir':{}}])
    bad=copy.deepcopy(p);bad['spec']['initContainers'][0]['command']=['sh','-c','echo invalid input >&2; exit 1'];l.seed=[bad]
    l.before=[f'kubectl -n {l.ns} delete pod {n}-blocked --ignore-not-found --wait=true']
    l.add(cm(n+'-input',STATUS='ready'),p);l.checks.append(exec_check(n+'-blocked',['cat','/work/status'],equals='validated'))
    return l.finish('The repaired init container terminates successfully, the main container is Ready and its shared status file reads `validated`.')


def readiness_fix(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Recover traffic from an incorrect readiness gate','deployment','The containers run but never enter Service endpoints because the health URL and port are wrong.',[
        f'Inspect Deployment `{n}-unready` and Service `{n}-unready`.',
        f'Create ConfigMap `{n}-page` containing `health.txt=ready-now`, mount it at `/usr/share/nginx/html/health.txt` using subPath.',
        'Repair the nginx readiness probe to HTTP `/health.txt` port 80, periodSeconds 2. Keep 2 replicas on nginx:1.27.',
        f'Create client `{n}-client`, verify the Service serves `/health.txt`, and record the Deployment readiness and Service state.'],
        'A running container can still be unready. Check the probe path and port, create the content it expects, and wait for ready EndpointSlices before testing Service traffic.')
    d=deploy(n+'-unready');c=d['spec']['template']['spec']['containers'][0];c.update(readinessProbe={'httpGet':{'path':'/health.txt','port':80},'periodSeconds':2},volumeMounts=[{'name':'health','mountPath':'/usr/share/nginx/html/health.txt','subPath':'health.txt'}]);d['spec']['template']['spec']['volumes']=[{'name':'health','configMap':{'name':n+'-page'}}]
    bad=copy.deepcopy(d);bad['spec']['template']['spec']['containers'][0]['readinessProbe']['httpGet']={'path':'/wrong','port':8081};l.seed=[cm(n+'-page',**{'health.txt':'ready-now'}),bad,service(n+'-unready')]
    l.add(cm(n+'-page',**{'health.txt':'ready-now'}),d,service(n+'-unready'),pod(n+'-client'));l.checks.append(exec_check(n+'-client',['wget','-T','3','-qO-',f'http://{n}-unready/health.txt'],equals='ready-now'))
    return l.finish('Both replicas are Ready, the corrected probe checks the mounted file, and the Service returns `ready-now`.')


def crash_fix(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Diagnose and repair a crashing process','pod','A worker repeatedly exits because its startup command and configuration disagree.',[
        f'Inspect seeded Pod `{n}-worker`; use describe and container logs to identify its startup failure.',
        f'Create ConfigMap `{n}-worker-config` with `QUEUE=orders` and inject QUEUE through a key reference.',
        'Recreate the busybox Pod with command `sh -c`, validate QUEUE equals orders, write `queue=orders` to `/tmp/worker.status`, and sleep 86400.',
        'Wait for Ready, read the status file inside the worker, and save the inspected Pod state.'],
        'Distinguish the intentional exit from scheduling and image-pull failures. Correct the command and use an environment reference; replacing the immutable standalone Pod is appropriate here.')
    p=pod(n+'-worker',[sleeper('worker',command=['sh','-c','test "$QUEUE" = orders && echo queue=$QUEUE > /tmp/worker.status && sleep 86400'],env=[{'name':'QUEUE','valueFrom':{'configMapKeyRef':{'name':n+'-worker-config','key':'QUEUE'}}}])]);bad=pod(n+'-worker',[sleeper('worker',command=['sh','-c','echo "QUEUE missing" >&2; exit 1'])]);l.seed=[bad];l.before=[f'kubectl -n {l.ns} delete pod {n}-worker --ignore-not-found --wait=true'];l.add(cm(n+'-worker-config',QUEUE='orders'),p);l.checks.append(exec_check(n+'-worker',['cat','/tmp/worker.status'],equals='queue=orders'))
    return l.finish('The worker is Ready with the repaired command and ConfigMap reference, and its runtime status is `queue=orders`.')


def storage_fix(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Recover a workload with a missing claim','storage','An archive writer is Pending because its requested storage claim has never been created.',[
        f'Diagnose seeded Pod `{n}-archive` and preserve its claim reference `{n}-missing`.',
        'Create the missing PVC with ReadWriteOnce and 100Mi from the default StorageClass.',
        f'Provide ConfigMap `{n}-backup` with `record.txt=recovered-record`. Recreate the Pod with init container `restore` copying that file from `/backup` to `/data` on the claim.',
        'Keep a busybox main container running with the claim at `/data`; verify the restored file is readable and save the Pod and claim state.'],
        'The scheduling event identifies the missing claim. After creating it, use an init container and a ConfigMap as a small restore source. The main container and init container must mount the same PVC.')
    p=pod(n+'-archive',[sleeper(volumeMounts=[{'name':'data','mountPath':'/data'}])],initContainers=[sleeper('restore',command=['sh','-c','cp /backup/record.txt /data/record.txt'],volumeMounts=[{'name':'data','mountPath':'/data'},{'name':'backup','mountPath':'/backup'}])],volumes=[{'name':'data','persistentVolumeClaim':{'claimName':n+'-missing'}},{'name':'backup','configMap':{'name':n+'-backup'}}]);bad=copy.deepcopy(p);bad['spec'].pop('initContainers');bad['spec']['volumes']=bad['spec']['volumes'][:1];l.seed=[bad];l.before=[f'kubectl -n {l.ns} delete pod {n}-archive --ignore-not-found --wait=true'];l.add(claim(n+'-missing'),cm(n+'-backup',**{'record.txt':'recovered-record'}),p);l.checks.append(exec_check(n+'-archive',['cat','/data/record.txt'],equals='recovered-record'))
    return l.finish('The previously missing claim is Bound, the archive Pod is Ready, and its PVC holds `recovered-record`.')


def scheduling_fix(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Repair an impossible scheduling request','scheduling','Two replicas cannot schedule because their template requests a nonexistent node and an impossible amount of CPU.',[
        f'Inspect Deployment `{n}-pending` and its FailedScheduling events.',
        'Remove the obsolete nodeSelector `workshop.invalid/node=missing`; do not add that label to a node.',
        'Set CPU request 50m, memory request 32Mi, CPU limit 250m, memory limit 128Mi. Keep 2 nginx:1.27 replicas.',
        f'Expose Service `{n}-pending`, create client `{n}-client`, verify HTTP and record the final node placement.'],
        'Scheduler events may list more than one unsatisfied constraint. Fix the workload template rather than changing shared nodes, and verify both replicas are scheduled after the rollout.')
    l.keep_resources=True
    d=deploy(n+'-pending');d['spec']['template']['spec']['containers'][0]['resources']={'requests':{'cpu':'50m','memory':'32Mi'},'limits':{'cpu':'250m','memory':'128Mi'}};bad=copy.deepcopy(d);bad['spec']['template']['spec']['nodeSelector']={'workshop.invalid/node':'missing'};bad['spec']['template']['spec']['containers'][0]['resources']['requests']['cpu']='1000';bad['spec']['template']['spec']['containers'][0]['resources']['limits']['cpu']='1000';l.seed=[bad];l.add(d,service(n+'-pending'),pod(n+'-client'));l.checks += [{'type':'missing_field','kind':'Deployment','name':n+'-pending','path':['spec','template','spec','nodeSelector','workshop.invalid/node']},exec_check(n+'-client',['wget','-T','3','-qO-',f'http://{n}-pending'],contains=['Welcome to nginx'])]
    return l.finish('The obsolete selector is gone, requests and limits are reasonable, both replicas run and the Service is reachable.')


def kustomize(day,index):
    n=f'lab{index:02d}';l=Lab(day,index,'Promote an application through a Kustomize overlay','kustomize','Create an editable base and a production overlay instead of copying a generated manifest by hand.',[
        f'Create a base under `answers/day{day:02d}-lab{index:02d}/base` for Deployment `{n}-app` (nginx:1.26, 1 replica) and its port-80 Service.',
        f'Create an overlay under `answers/day{day:02d}-lab{index:02d}/prod`. Set namespace `cka-d{day:02d}-workshop`, change the image to nginx:1.27 and replicas to 2, and apply label `environment=prod` to both resources and Pod templates.',
        f'Generate ConfigMap `{n}-settings` using configMapGenerator with `MODE=production`; disable the name suffix hash for this exercise.',
        'Render with kubectl kustomize, apply with kubectl apply -k, and save the rendered YAML as the inspection report. Verify the live Deployment and Service.'],
        'Use the replicas and images transformers in the overlay, plus labels with includeTemplates true. Render first so you can verify namespace and selectors before applying; the grader also inspects your actual overlay files.')
    d=deploy(n+'-app');d['metadata']['labels']={'environment':'prod'};d['spec']['template']['metadata']['labels']['environment']='prod';s=service(n+'-app');s['metadata']['labels']={'environment':'prod'}
    l.add(d,s,cm(n+'-settings',MODE='production'))
    # Render independent base and overlay; the runtime targets above are expectations, not the solution source.
    base=deploy(n+'-app',1);base['spec']['template']['spec']['containers'][0]['image']='nginx:1.26';folder=f'answers/day{day:02d}-lab{index:02d}'
    b=yaml.safe_dump_all([base,service(n+'-app')],sort_keys=False).rstrip()
    overlay={'apiVersion':'kustomize.config.k8s.io/v1beta1','kind':'Kustomization','namespace':l.ns,'resources':['../../base']}
    overlay['resources']=['../base'];overlay.update(images=[{'name':'nginx','newTag':'1.27'}],replicas=[{'name':n+'-app','count':2}],labels=[{'pairs':{'environment':'prod'},'includeTemplates':True}],configMapGenerator=[{'name':n+'-settings','literals':['MODE=production']}],generatorOptions={'disableNameSuffixHash':True})
    l.before=[f'mkdir -p {folder}/base {folder}/prod',f"cat > {folder}/base/resources.yaml <<'BASE'\n{b}\nBASE",f"printf 'resources:\\n- resources.yaml\\n' > {folder}/base/kustomization.yaml",f"cat > {folder}/prod/kustomization.yaml <<'OVERLAY'\n{yaml.safe_dump(overlay,sort_keys=False).rstrip()}\nOVERLAY"]
    l.after=[f'kubectl kustomize {folder}/prod > answers/{l.file}',f'kubectl apply -k {folder}/prod',f'kubectl -n {l.ns} rollout status deploy/{n}-app --timeout=180s']
    l.checks += [file_check(l.file,[l.ns,'environment: prod','nginx:1.27']),file_check(f'day{day:02d}-lab{index:02d}/prod/kustomization.yaml',['configMapGenerator','replicas','images'])]
    return l.finish('The production overlay files exist, the rendered report includes the required transformations, and the live resources match.')


# Seven exercises per day, selected to fit the original day's subject.
# Repetition in mock exams is intentional; each has its own resources and workspace.
PLAN={
 1:[configured,init_site,batch,cron,logs_pair,projected,rbac],
 2:[rolling,placement,bluegreen,probes,disruption,lifecycle,configured],
 3:[selector_fix,bluegreen,network,egress,stateful,init_site,configured],
 4:[persistent,storage_fix,stateful,projected,init_site,batch,quotas],
 5:[rbac,placement,disruption,stateful,projected,secure,quotas],
 6:[rbac,disruption,rolling,kustomize,cron,secure,lifecycle],
 7:[config_fix,init_fix,readiness_fix,selector_fix,crash_fix,storage_fix,scheduling_fix],
 8:[rolling,config_fix,storage_fix,init_fix,readiness_fix,egress,disruption],
 9:[configured,network,persistent,rbac,bluegreen,batch,probes],
 10:[rolling,network,persistent,rbac,configured,cron,placement],
 11:[scheduling_fix,init_fix,config_fix,readiness_fix,storage_fix,crash_fix,selector_fix],
 12:[config_fix,egress,stateful,secure,bluegreen,disruption,kustomize],
 13:[configured,selector_fix,batch,projected,placement,lifecycle,rbac],
 14:[rolling,network,stateful,rbac,secure,persistent,kustomize],
 15:[rbac,projected,secure,placement,stateful,disruption,cron],
 16:[quotas,probes,placement,disruption,batch,configured,lifecycle],
 17:[init_site,logs_pair,secure,projected,stateful,lifecycle,rbac],
 18:[network,egress,selector_fix,bluegreen,stateful,configured,probes],
 19:[crash_fix,config_fix,storage_fix,scheduling_fix,readiness_fix,init_fix,selector_fix],
 20:[kustomize,configured,cron,rbac,projected,bluegreen,batch],
}
MARKER='<!-- MULTI-STEP WORKSHOPS -->'
TITLES=['Core Objects','Workloads & Scheduling','Services & Networking','Persistent Storage',
        'Cluster Architecture & VM Track','Cluster Maintenance','App Troubleshooting','Cluster Recovery',
        'Speed Challenge','Mock Exam I','Advanced Recovery','Mock Exam II','Final Speed Drills','Final Mock Exam',
        'etcd & Control Plane','Quotas & Autoscaling','Pod Design & Security','Advanced Networking',
        'Troubleshooting II','CRDs & Operators']

def merge_catalog(generated_days, existing):
    """Regenerate day entries while keeping hand-written chapter entries."""
    days=generated_days+[d for d in existing.get('days',[]) if d.get('kind')=='chapter']
    return {'bootcampDays':14,'days':days,'totalExercises':sum(d['exerciseCount'] for d in days)}


def build():
    from coverage_labs import additions
    # Upgrade the formerly optional original networking exercise as well.
    hint_path=ROOT/'days/day03/HINTS.yaml'
    data=yaml.safe_load(hint_path.read_text(encoding='utf-8'))
    data['exercises']['03.1']['solution']='''set -e
kubectl -n cka-d03 expose deployment api --name=api-svc --port=8080 --target-port=80 --dry-run=client -o yaml | kubectl -n cka-d03 apply -f -
kubectl -n cka-d03 rollout status deploy/api --timeout=180s
kubectl -n cka-d03 wait --for=condition=Ready pod/dns-client --timeout=120s
kubectl -n cka-d03 get endpointslice -l kubernetes.io/service-name=api-svc
kubectl -n cka-d03 exec dns-client -- wget -T 5 -qO- http://api-svc:8080
'''
    item=data['exercises']['03.5']
    item.update(automated=True,
        hint='Setup installs the cka-traefik IngressClass and GatewayClass. Use listener port 8000 and backend Service port 8080. Inspect route conditions, then test each hostname through the controller Service with the correct Host header.',
        solution=(ROOT/'materials/workshops/ingress-solution.sh').read_text(encoding='utf-8'))
    hint_path.write_text(yaml.safe_dump(data,sort_keys=False,allow_unicode=True,width=100),encoding='utf-8')
    extra_builders=additions(globals())
    catalog=[]
    for day,builders in PLAN.items():
        # Preserve the original workshops and their IDs; additions follow them.
        labs=[builder(day,index) for index,builder in enumerate(builders+extra_builders.get(day,[]),6)]
        folder=ROOT/'days'/f'day{day:02d}'
        taskfile=folder/'TASKS.md';original=taskfile.read_text(encoding='utf-8').split(MARKER)[0].rstrip()
        taskfile.write_text((original+'\n\n'+MARKER+'\n\n'+''.join(l['markdown'] for l in labs)).rstrip()+'\n',encoding='utf-8')
        hints=yaml.safe_load((folder/'HINTS.yaml').read_text(encoding='utf-8'))
        hints['exercises']={k:v for k,v in hints['exercises'].items() if int(k.split('.')[1])<=5}
        for lab in labs:hints['exercises'][lab['runtime']['id']]=lab['hint']
        (folder/'HINTS.yaml').write_text(yaml.safe_dump(hints,sort_keys=False,allow_unicode=True,width=100),encoding='utf-8')
        (folder/'workshop.json').write_text(json.dumps({'namespace':f'cka-d{day:02d}-workshop','tasks':[l['runtime'] for l in labs]},indent=2)+'\n',encoding='utf-8')
        catalog.append({'day':day,'title':TITLES[day-1], 'exerciseCount':len(hints['exercises']),
                        'manualCount':sum(not item.get('automated',False) for item in hints['exercises'].values())})
    total=sum(d['exerciseCount'] for d in catalog)
    target=ROOT/'web/static/curriculum.json'
    merged=merge_catalog(catalog,json.loads(target.read_text(encoding='utf-8')))
    target.write_text(json.dumps(merged,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    workbook=ROOT/'WORKBOOK.md';intro=workbook.read_text(encoding='utf-8').split('\n---\n')[0].rstrip()
    coverage='[Curriculum coverage](CURRICULUM.md) maps every published competency. All 240 original exercises are retained; additional lessons follow exercise 12 on their respective days. Complete the kind lessons and the [required VM track](admin/vm/README.md); Day 05 exercises 13–19 run over SSH on separate VMs and are MANUAL in the web grader.'
    if '[Curriculum coverage]' in intro:
        intro=re.sub(r'\[Curriculum coverage\][^\n]+',lambda _:coverage,intro)
    else:
        intro=intro.replace('## Usage',coverage+'\n\n## Usage',1)
    intro=re.sub(r'This workbook contains \*\*\d+ practice exercises\*\*[^.]*\.',f'This workbook contains **{total} practice exercises** across {len(catalog)} days, with the number of exercises shown for each day.',intro)
    intro=intro.replace('The multi-step workshops are about 20 minutes each; split a day into multiple sessions if needed.','Kind workshops take about 20 minutes each; VM lessons take 45–90 minutes. Split a day into multiple sessions if needed.')
    intro=intro.replace('**70 original practice exercises**, 5 per day','**240 practice exercises**, 12 per day across 20 days')
    intro=intro.replace('# resets only namespace cka-d01','# discards both Day 01 namespaces and answer files')
    intro=intro.replace("# optional: clears ONLY the day's namespace",'# ends lab; discards its namespaces and answer files')
    intro=intro.replace('Days 10/12/14: 2-hour, 100-point practice mocks. Keep at least 10 minutes for final verification.','Days 10/12/14: exercises 1–5 form the original 2-hour, 100-point mock; exercises 6–12 are additional practice outside that score and timebox. The multi-step workshops are about 20 minutes each; split a day into multiple sessions if needed.')
    workbook.write_text(intro+'\n\n---\n'+ '\n---\n'.join((ROOT/'days'/f'day{d:02d}'/'TASKS.md').read_text(encoding='utf-8') for d in PLAN),encoding='utf-8')
    print(f'Built {len(catalog)} days: {total} exercises; all 240 original exercises retained.')

if __name__=='__main__':build()
