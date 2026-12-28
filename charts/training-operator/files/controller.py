"""Small real reconciliation loop; deliberately limited to its own namespace.

This teaching controller is not a production operator framework. TLS and scoped
service-account RBAC are used for every API call; children have owner references.
"""
import hashlib
import json
import os
from pathlib import Path
import ssl
import time
import urllib.error
import urllib.request

TOKEN_DIR = Path('/var/run/secrets/kubernetes.io/serviceaccount')
NAMESPACE = os.environ['WATCH_NAMESPACE']
BASE = 'https://kubernetes.default.svc'
TLS = ssl.create_default_context(cafile=str(TOKEN_DIR / 'ca.crt'))


def request(method, path, body=None):
    headers = {'Authorization': 'Bearer ' + (TOKEN_DIR / 'token').read_text().strip()}
    if body is not None:
        headers['Content-Type'] = 'application/merge-patch+json' if method == 'PATCH' else 'application/json'
    req = urllib.request.Request(BASE + path, data=None if body is None else json.dumps(body).encode(), headers=headers, method=method)
    with urllib.request.urlopen(req, context=TLS, timeout=10) as response:
        return json.load(response)


def upsert(collection, obj):
    path = collection + '/' + obj['metadata']['name']
    try:
        current = request('GET', path)
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
        return request('POST', collection, obj)
    # Refuse to take ownership of an unrelated existing object.
    owner = obj['metadata']['ownerReferences'][0]['uid']
    if not any(r.get('uid') == owner for r in current['metadata'].get('ownerReferences', [])):
        raise ValueError('Child name already owned by another resource: ' + path)
    return request('PATCH', path, obj)


def reconcile(app):
    meta = app['metadata']
    if meta.get('deletionTimestamp'):
        return
    name, spec = meta['name'], app['spec']
    owner = [{'apiVersion': app['apiVersion'], 'kind': 'WebApp', 'name': name, 'uid': meta['uid'], 'controller': True, 'blockOwnerDeletion': False}]
    def metadata():
        return {'name': name, 'namespace': NAMESPACE, 'ownerReferences': owner}
    core = f'/api/v1/namespaces/{NAMESPACE}'
    apps = f'/apis/apps/v1/namespaces/{NAMESPACE}'
    digest = hashlib.sha256(spec['message'].encode()).hexdigest()[:16]
    upsert(core + '/configmaps', {'apiVersion': 'v1', 'kind': 'ConfigMap', 'metadata': metadata(), 'data': {'index.html': spec['message']}})
    dep = upsert(apps + '/deployments', {
        'apiVersion': 'apps/v1', 'kind': 'Deployment', 'metadata': metadata(),
        'spec': {'replicas': spec['replicas'], 'selector': {'matchLabels': {'webapp': name}},
                 'template': {'metadata': {'labels': {'webapp': name}, 'annotations': {'training.cka.io/content': digest}},
                              'spec': {'containers': [{'name': 'web', 'image': 'nginx:1.27',
                                      'resources': {'requests': {'cpu': '25m', 'memory': '16Mi'}, 'limits': {'cpu': '200m', 'memory': '96Mi'}},
                                      'readinessProbe': {'httpGet': {'path': '/', 'port': 80}, 'periodSeconds': 2},
                                      'volumeMounts': [{'name': 'content', 'mountPath': '/usr/share/nginx/html', 'readOnly': True}]}],
                                      'volumes': [{'name': 'content', 'configMap': {'name': name}}]}}}})
    upsert(core + '/services', {'apiVersion': 'v1', 'kind': 'Service', 'metadata': metadata(),
                               'spec': {'selector': {'webapp': name}, 'ports': [{'name': 'http', 'port': 80, 'targetPort': 80}]}})
    ready = (dep.get('status', {}).get('observedGeneration', 0) >= dep['metadata']['generation']
             and dep.get('status', {}).get('readyReplicas', 0) == spec['replicas']
             and dep.get('status', {}).get('updatedReplicas', 0) == spec['replicas'])
    request('PATCH', f'/apis/training.cka.io/v1/namespaces/{NAMESPACE}/webapps/{name}/status',
            {'status': {'observedGeneration': meta['generation'], 'readyReplicas': dep.get('status', {}).get('readyReplicas', 0),
                        'conditions': [{'type': 'Ready', 'status': 'True' if ready else 'False', 'observedGeneration': meta['generation'],
                                        'reason': 'Reconciled' if ready else 'Progressing'}]}})


if __name__ == '__main__':
    while True:
        try:
            for app in request('GET', f'/apis/training.cka.io/v1/namespaces/{NAMESPACE}/webapps')['items']:
                try:
                    reconcile(app)
                except Exception as exc:
                    print('Reconcile failed:', app['metadata']['name'], str(exc), flush=True)
        except Exception as exc:
            print('List failed:', str(exc), flush=True)
        time.sleep(3)
