"""Append missing CKA competencies without replacing existing workshops.

Imported by build.py after its authoring helpers are defined. The VM lessons are
explicitly MANUAL; evidence text cannot silently certify an external cluster.
"""
import copy
from pathlib import Path
import yaml


def additions(h):
    Lab, resource, pod, deploy, service, cm, claim, container, sleeper, exec_check = (
        h[n] for n in ('Lab','resource','pod','deploy','service','cm','claim','container','sleeper','exec_check'))

    def loadbalancer(day,index):
        l=Lab(day,index,'Serve traffic through a real LoadBalancer','service',
              'MetalLB is installed by setup. Expose an application through an assigned external address, then test that address from a Pod.',[
              'Create Deployment `lb-web` (2 nginx:1.27 replicas) and Service `lb-web`, type LoadBalancer, port 80 to 80.',
              'Create busybox Pod `lb-client`. Wait for status.loadBalancer.ingress to contain an IP.',
              'Use that assigned IP, rather than clusterIP or port-forward, to fetch HTTP. Inspect the ready EndpointSlices.',
              'Save the Service status and the successful HTTP response in the inspection report.'],
              'An EXTERNAL-IP of Pending is not success. Inspect MetalLB events and pool allocation, then test the assigned IP from inside kind networking.')
        l.add(deploy('lb-web'),service('lb-web',type='LoadBalancer'),pod('lb-client'))
        l.checks.append({'type':'service_http','pod':'lb-client','name':'lb-web','external':True,'contains':['Welcome to nginx']})
        l.after=[f'for i in $(seq 1 60); do IP=$(kubectl -n {l.ns} get svc lb-web -o jsonpath="{{.status.loadBalancer.ingress[0].ip}}"); [ -n "$IP" ] && break; sleep 2; done',
                 'test -n "$IP"',f'kubectl -n {l.ns} exec lb-client -- wget -T 5 -qO- "http://$IP" > answers/{l.file}',
                 f'kubectl -n {l.ns} get svc lb-web -o yaml >> answers/{l.file}']
        l.checks.append({'type':'file','name':l.file,'contains':['LoadBalancer','Welcome to nginx']})
        return l.finish('The LoadBalancer has an assigned IP and HTTP through that IP succeeds.')

    def route_repair(day,index):
        l=Lab(day,index,'Repair a rejected Gateway HTTPRoute','service',
              'A seeded HTTPRoute refers to a nonexistent backend port. Diagnose status.parents conditions before repairing it.',[
              'Inspect `route-gateway` and HTTPRoute `broken-route`, including Accepted and ResolvedRefs.',
              'Keep hostname `repair.cka.local`, Gateway listener port 8000, and prefix `/`. Correct the backend to Service `route-web` port 80.',
              'Create client `route-client`. Verify HTTP with Host repair.cka.local through cka-traefik.cka-network-system.svc.cluster.local port 80.',
              'Wait for the Gateway to be Programmed and the route Accepted with ResolvedRefs, then save the route status.'],
              'Gateway listener ports must match the controller entrypoint. BackendRef.port is the Service port, not the target container port. A created route can still have unresolved references.')
        gateway={'apiVersion':'gateway.networking.k8s.io/v1','kind':'Gateway','metadata':{'name':'route-gateway'},'spec':{'gatewayClassName':'cka-traefik','listeners':[{'name':'http','protocol':'HTTP','port':8000,'hostname':'repair.cka.local'}]}}
        route={'apiVersion':'gateway.networking.k8s.io/v1','kind':'HTTPRoute','metadata':{'name':'broken-route'},'spec':{'parentRefs':[{'name':'route-gateway','sectionName':'http'}],'hostnames':['repair.cka.local'],'rules':[{'matches':[{'path':{'type':'PathPrefix','value':'/'}}],'backendRefs':[{'name':'route-web','port':80}]}]}}
        bad=copy.deepcopy(route);bad['spec']['rules'][0]['backendRefs'][0]['port']=81
        l.seed=[deploy('route-web'),service('route-web'),gateway,bad]
        l.add(deploy('route-web'),service('route-web'),gateway,route,pod('route-client'))
        l.checks += [{'type':'condition','kind':'Gateway','name':'route-gateway','condition':'Programmed'},
                     {'type':'route_conditions','name':'broken-route','gateway':'route-gateway'},
                     exec_check('route-client',['wget','-T','5','-qO-','--header=Host: repair.cka.local','http://cka-traefik.cka-network-system.svc.cluster.local'],contains=['Welcome to nginx'])]
        l.commands=[f'kubectl -n {l.ns} wait --for=condition=Programmed gateway/route-gateway --timeout=120s',
                    f'for i in $(seq 1 30); do kubectl -n {l.ns} exec route-client -- wget -T 3 -qO- --header="Host: repair.cka.local" http://cka-traefik.cka-network-system.svc.cluster.local && break; sleep 2; done']
        result=l.finish('The Gateway and route report current successful conditions, and host-based traffic reaches nginx.')
        result['hint']['docs'].append({'title':'HTTP routing','url':'https://gateway-api.sigs.k8s.io/guides/http-routing/'})
        return result

    def storageclass(day,index):
        l=Lab(day,index,'Create a StorageClass and verify topology-aware provisioning','storage',
              'Configure a new class instead of relying on the default. The installed local-path provisioner supports delayed binding.',[
              'Create StorageClass `cka-d04-delayed`: provisioner rancher.io/local-path, reclaimPolicy Delete, volumeBindingMode WaitForFirstConsumer. Do not make it default.',
              'Create PVC `delayed-data`, ReadWriteOnce, 100Mi, explicitly selecting that class. Observe Pending before adding a consumer.',
              'Create busybox Pod `delayed-writer` mounting the claim at `/data`, write `class-ready` to `/data/proof.txt`.',
              'Inspect the resulting PV class, reclaim policy and node affinity; record why binding waited for the consumer.'],
              'With WaitForFirstConsumer, a Pending claim alone is expected. Let the scheduler select a node; avoid nodeName, which bypasses scheduling and can leave the claim Pending.')
        sc={'apiVersion':'storage.k8s.io/v1','kind':'StorageClass','metadata':{'name':'cka-d04-delayed'},'provisioner':'rancher.io/local-path','reclaimPolicy':'Delete','volumeBindingMode':'WaitForFirstConsumer'}
        pvc=claim('delayed-data');pvc['spec']['storageClassName']='cka-d04-delayed'
        p=pod('delayed-writer',[sleeper(volumeMounts=[{'name':'data','mountPath':'/data'}])],volumes=[{'name':'data','persistentVolumeClaim':{'claimName':'delayed-data'}}])
        l.add(sc,pvc,p);l.commands=[f'kubectl -n {l.ns} exec delayed-writer -- sh -c "echo class-ready > /data/proof.txt"']
        l.checks += [exec_check('delayed-writer',['cat','/data/proof.txt'],equals='class-ready'),{'type':'claim_provisioning','name':'delayed-data','class':'cka-d04-delayed','reclaim':'Delete'}]
        return l.finish('The custom class provisions a Bound claim with node affinity, and its consumer reads class-ready.')

    def dns_repair(day,index):
        l=Lab(day,index,'Repair and configure a CoreDNS component with Kustomize','service',
              'An isolated CoreDNS Deployment has an invalid Corefile. Fix this component without breaking the shared kube-system DNS.',[
              'Inspect the logs of seeded Deployment `lab-dns` to identify its invalid plugin.',
              'Create a Kustomize directory under `answers/dns-component` containing the ConfigMap, Deployment and Service. Repair Corefile to serve zone `exam.internal` on port 1053 using hosts: `10.20.30.40 api.exam.internal`.',
              'Keep image registry.k8s.io/coredns/coredns:v1.12.0, mount the Corefile at /etc/coredns, and expose Service lab-dns UDP and TCP port 53 to 1053.',
              'Apply the component with kubectl apply -k, restart the Deployment, and use busybox Pod dns-test to query api.exam.internal through the Service IP. Save logs and the successful answer.'],
              'Read the startup error before editing. CoreDNS can run without Kubernetes API access for a hosts-only zone. Editing a mounted ConfigMap alone may require a restart if the Corefile has no reload plugin.')
        core='exam.internal:1053 {\n    errors\n    log\n    hosts {\n        10.20.30.40 api.exam.internal\n    }\n}\n'
        d=deploy('lab-dns',1);d['spec']['template']['spec']['containers']=[container('dns','registry.k8s.io/coredns/coredns:v1.12.0',args=['-conf','/etc/coredns/Corefile'],volumeMounts=[{'name':'config','mountPath':'/etc/coredns'}])];d['spec']['template']['spec']['volumes']=[{'name':'config','configMap':{'name':'lab-dns'}}]
        s=service('lab-dns');s['spec']['ports']=[{'name':'dns','port':53,'targetPort':1053,'protocol':'UDP'},{'name':'dns-tcp','port':53,'targetPort':1053,'protocol':'TCP'}]
        l.seed=[cm('lab-dns',Corefile=core.replace('errors','invalid_training_plugin')),d,s]
        l.add(cm('lab-dns',Corefile=core),d,s,pod('dns-test'))
        folder='answers/dns-component'
        manifests=yaml.safe_dump_all(l.targets,sort_keys=False).rstrip()
        l.before=[f'mkdir -p {folder}',f"cat > {folder}/resources.yaml <<'COMPONENT'\n{manifests}\nCOMPONENT",f"printf 'resources:\\n- resources.yaml\\n' > {folder}/kustomization.yaml"]
        l.post_apply=[f'kubectl -n {l.ns} apply -k {folder}',f'kubectl -n {l.ns} rollout restart deploy/lab-dns']
        l.commands=[f'IP=$(kubectl -n {l.ns} get svc lab-dns -o jsonpath="{{.spec.clusterIP}}")',f'kubectl -n {l.ns} exec dns-test -- nslookup api.exam.internal "$IP" > answers/{l.file}',f'kubectl -n {l.ns} logs deploy/lab-dns >> answers/{l.file}']
        l.checks += [{'type':'dns_query','pod':'dns-test','service':'lab-dns','query':'api.exam.internal','answer':'10.20.30.40'},{'type':'file','name':'dns-component/kustomization.yaml','contains':['resources']}]
        result=l.finish('CoreDNS runs, the custom DNS answer is correct, and editable Kustomize files exist.')
        result['runtime']['checks'].append({'type':'file','name':l.file,'contains':['10.20.30.40']})
        return result

    def operator_install(day,index):
        l=Lab(day,index,'Install and configure an operator with Helm','deployment',
              'Install the provided educational WebApp operator. Unlike a CRD alone, its controller reconciles custom resources into running workloads.',[
              'Install chart charts/training-operator as release web-operator into cka-d20-workshop. Inspect its CRD webapps.training.cka.io, service account, namespaced RBAC and Deployment.',
              'Create WebApp `demo`: spec.message=operator-ready, spec.replicas=2.',
              'Create busybox client operator-client. Confirm Deployment demo has 2 Ready replicas, ownerReferences point to the WebApp, and Service demo returns operator-ready.',
              'Save the Helm release and live custom-resource status. The controller must remain running.'],
              'The chart includes its CRD under crds/. Wait for the operator rollout, then apply a WebApp. Inspect controller logs if the custom resource exists but its children do not.')
        cr={'apiVersion':'training.cka.io/v1','kind':'WebApp','metadata':{'name':'demo'},'spec':{'message':'operator-ready','replicas':2}}
        l.add(cr,pod('operator-client'))
        l.before=[f'helm upgrade --install web-operator charts/training-operator -n {l.ns} --wait --timeout 180s']
        l.commands=[f'for i in $(seq 1 60); do kubectl -n {l.ns} get deploy demo >/dev/null 2>&1 && break; sleep 2; done',f'kubectl -n {l.ns} rollout status deploy/demo --timeout=180s',f'kubectl -n {l.ns} wait --for=condition=Ready webapp/demo --timeout=120s']
        l.checks += [{'type':'ready','kind':'Deployment','name':'web-operator'}, {'type':'operator_child','name':'demo','replicas':2}, exec_check('operator-client',['wget','-T','5','-qO-','http://demo'],equals='operator-ready')]
        return l.finish('The real operator is running and its custom resource produces owned, healthy child workloads serving the configured message.')

    def operator_reconcile(day,index):
        l=Lab(day,index,'Verify operator updates and self-healing','deployment',
              'Exercise reconciliation rather than editing generated resources by hand. Install the chart if exercise 20.13 has not been completed.',[
              'Create WebApp `healing`, spec.message=before, spec.replicas=1; wait for its generated Deployment.',
              'Change the custom resource to message=after and replicas=2. Wait until the generated Deployment and the HTTP body converge.',
              'Delete only Deployment healing. Leave the WebApp and controller running, and wait for the controller to recreate it.',
              'Create client healing-client, prove HTTP returns after, and inspect the regenerated owner reference and current WebApp status.'],
              'The operator, not a one-time apply command, must recreate the missing Deployment. Change spec on the custom resource and inspect its observedGeneration and Ready condition.')
        cr={'apiVersion':'training.cka.io/v1','kind':'WebApp','metadata':{'name':'healing'},'spec':{'message':'after','replicas':2}}
        l.add(cr,pod('healing-client'))
        l.before=[f'helm upgrade --install web-operator charts/training-operator -n {l.ns} --wait --timeout 180s',f"kubectl -n {l.ns} apply -f - <<'BEFORE'\n{yaml.safe_dump({**cr,'spec':{'message':'before','replicas':1}},sort_keys=False)}BEFORE",f'for i in $(seq 1 60); do kubectl -n {l.ns} get deploy healing >/dev/null 2>&1 && break; sleep 2; done',f'kubectl -n {l.ns} rollout status deploy/healing --timeout=180s']
        l.commands=[f'kubectl -n {l.ns} delete deployment healing --wait=true',f'for i in $(seq 1 60); do kubectl -n {l.ns} get deploy healing >/dev/null 2>&1 && break; sleep 2; done',f'kubectl -n {l.ns} rollout status deploy/healing --timeout=180s',f'for i in $(seq 1 30); do BODY=$(kubectl -n {l.ns} exec healing-client -- wget -T 3 -qO- http://healing) && [ "$BODY" = after ] && break; sleep 2; done', '[ "$BODY" = after ]']
        l.checks += [{'type':'ready','kind':'Deployment','name':'web-operator'},{'type':'operator_child','name':'healing','replicas':2},exec_check('healing-client',['wget','-T','5','-qO-','http://healing'],equals='after')]
        l.commands.append(f'kubectl -n {l.ns} wait --for=condition=Ready webapp/healing --timeout=120s')
        return l.finish('The controller recreates an owned Deployment with 2 Ready replicas and the updated HTTP content.')

    vm_titles=[('01-infrastructure','Prepare Linux, containerd and Kubernetes packages'),('02-bootstrap','Bootstrap kubeadm and join a worker'),('03-ha','Build and test a highly available control plane'),('04-upgrade','Upgrade a kubeadm cluster one minor version'),('05-interfaces','Diagnose CRI, CNI and CSI interfaces'),('06-recovery','Recover node services and control-plane certificates'),('07-capstone','Complete a VM cluster operations capstone')]
    def vm_lesson(day,index):
        slug,title=vm_titles[index-13]
        path=Path(__file__).resolve().parents[2]/'admin'/'vm'/f'{slug}.md'
        content=path.read_text(encoding='utf-8')
        solution=content.split('<!-- SOLUTION -->',1)[1].split('```bash\n',1)[1].split('\n```',1)[0]
        task=f'## Exercise {day:02d}.{index} — {title} [VM ONLY · MANUAL] (45–90 min)\n\n'
        task+='**Workspace:** Separate disposable Linux VMs accessed by SSH. The browser terminal remains connected to kind; it cannot operate these VMs.\n\n'
        task+=content.split('<!-- SOLUTION -->',1)[0].split('\n',1)[1].strip()+'\n\n'
        task+=f'**Full runbook and reference answer:** `admin/vm/{slug}.md`. Read `admin/vm/README.md` first.\n\n'
        return {'markdown':task,'hint':{'docs':[{'title':'kubeadm administration','url':'https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/'}],
                'hint':'Use SSH to the dedicated VMs and follow the role-specific commands in this runbook. Keep the VM kubeconfig separate. Run the VM verifier on the indicated hosts; the kind grader deliberately reports MANUAL.',
                'solution':f'# VM ONLY: SSH to the indicated VM; not namespace cka-d{day:02d}-workshop.\n'+solution+'\n','automated':False},
                'runtime':{'id':f'{day:02d}.{index}','title':title+' [VM ONLY]','manual':True,'seed':[],'checks':[]}}

    return {3:[loadbalancer,route_repair],4:[storageclass],5:[vm_lesson]*7,8:[dns_repair],20:[operator_install,operator_reconcile]}
