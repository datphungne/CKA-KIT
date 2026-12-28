"""Chapter 5: Services, DNS, NetworkPolicy, Ingress and Gateway API."""
from builder import DOCS as K, Chapter, execs, field, has, ready, resource

ch = Chapter(5, 'Network: Service, DNS, Policy, Ingress')
SVC = K + 'concepts/services-networking/service/'
DNS = K + 'concepts/services-networking/dns-pod-service/'
NP = K + 'concepts/services-networking/network-policies/'
ING = K + 'concepts/services-networking/ingress/'
GW = K + 'concepts/services-networking/gateway/'
CONTROLLER = 'http://cka-traefik.cka-network-system.svc.cluster.local'
WELCOME = ['Welcome to nginx']


def apply(manifest, *after):
    return "cat > /tmp/answer.yaml <<'EOF'\n" + manifest.strip() + '\nEOF\nkubectl apply -f /tmp/answer.yaml\n' + '\n'.join(after)


def retry(command):
    return f'for i in $(seq 1 30); do {command} && break; sleep 2; done\n{command}'


def http(pod, url, host=None):
    args = ['wget', '-T', '5', '-qO-'] + ([f'--header=Host: {host}'] if host else []) + [url]
    return execs(pod, args, contains=WELCOME)


def curl(pod, url):
    return execs(pod, ['curl', '-s', '-m', '5', url], contains=WELCOME)


def blocked(pod, service):
    return {'type': 'blocked', 'pod': pod, 'host': service}


def service(name, spec_app, port=80, target=80):
    return {'apiVersion': 'v1', 'kind': 'Service', 'metadata': {'name': name},
            'spec': {'selector': {'app': spec_app}, 'ports': [{'port': port, 'targetPort': target}]}}


def deployment(name, replicas=2):
    return {'apiVersion': 'apps/v1', 'kind': 'Deployment', 'metadata': {'name': name},
            'spec': {'replicas': replicas, 'selector': {'matchLabels': {'app': name}},
                     'template': {'metadata': {'labels': {'app': name}},
                                  'spec': {'containers': [{'name': 'nginx', 'image': 'nginx:1.27'}]}}}}


def pod(name, labels, image='nginx:1.27'):
    box = {'name': 'main', 'image': image}
    if image.startswith('busybox'):
        box['command'] = ['sh', '-c', 'sleep 86400']
    return {'apiVersion': 'v1', 'kind': 'Pod', 'metadata': {'name': name, 'labels': labels}, 'spec': {'containers': [box]}}


ch.lesson('Give Pods one stable address', 10,
    'Deployment `web` is running. Create a ClusterIP Service `web-svc` on port 80 for it.',
    'a request from Pod `client` to `http://web-svc` returns the nginx page.',
    'kubectl get svc,endpointslices\nkubectl exec client -- wget -qO- http://web-svc',
    '`kubectl expose deployment`.',
    [('Service', SVC)],
    'kubectl rollout status deployment/web --timeout=180s\nkubectl expose deployment web --name=web-svc --port=80 --target-port=80\n' + retry('kubectl exec client -- wget -T 3 -qO /dev/null http://web-svc'),
    [field('Service', 'web-svc', ['spec', 'selector', 'app'], 'web'), http('client', 'http://web-svc')],
    f'''
## Là gì

Pod sinh ra và mất đi, IP đổi liên tục. **Service** cho một tên và một IP cố định đứng trước nhóm Pod, chọn bằng label, và chia đều request.

Client gọi một địa chỉ ClusterIP cố định của `web-svc`; Service chuyển tiếp tới một trong các Pod có label `app=web`, dù IP của các Pod đó thay đổi.

Danh sách IP Pod phía sau nằm trong **EndpointSlice**, tự cập nhật khi Pod Ready hoặc mất.

## Lệnh và YAML mẫu

```bash
kubectl expose deployment web --name=web-svc --port=80 --target-port=80
kubectl get endpointslices -l kubernetes.io/service-name=web-svc
```

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web-svc
spec:
  type: ClusterIP
  selector:
    app: web
  ports:
  - port: 80          # cổng của Service
    targetPort: 80    # cổng container
```

## Lỗi hay gặp

- Nhầm `port` với `targetPort`.
- Tạo Service trước khi Pod Ready rồi thử ngay: chờ vài giây.

## Mẹo thi

`expose` tự lấy selector đúng từ Deployment, ít sai hơn viết tay. Xem [Service]({SVC}).
''')

ch.lesson('A Service with no endpoints', 10,
    'Service `orders` does not answer, although Deployment `orders` is healthy. Fix the Service.',
    'a request from `client` to `http://orders` works.',
    'kubectl get endpointslices -l kubernetes.io/service-name=orders',
    'Compare the Service selector with the labels of the Pods.',
    [('Debug Services', K + 'tasks/debug/debug-application/debug-service/')],
    'kubectl set selector service/orders app=orders\n' + retry('kubectl exec client -- wget -T 3 -qO /dev/null http://orders'),
    [field('Service', 'orders', ['spec', 'selector', 'app'], 'orders'), http('client', 'http://orders')],
    f'''
## Là gì

Service chỉ gửi traffic tới Pod **khớp selector và đang Ready**. Không có endpoint thì kết nối bị từ chối hoặc treo, dù Pod vẫn khỏe.

## Lệnh và YAML mẫu

```bash
kubectl describe svc orders                 # Selector và Endpoints
kubectl get endpointslices -l kubernetes.io/service-name=orders
kubectl get pods --show-labels
kubectl set selector service/orders app=orders
```

Quy trình gỡ lỗi: Pod Ready chưa → selector khớp chưa → có endpoint chưa → `targetPort` đúng chưa → NetworkPolicy có chặn không.

## Lỗi hay gặp

- Sửa label của Pod thay vì selector của Service: Pod tạo lại là mất.

## Mẹo thi

`Endpoints: <none>` gần như luôn là selector sai hoặc Pod chưa Ready. Xem [Debug Services]({K}tasks/debug/debug-application/debug-service/).
''')

ch.lesson('The wrong target port', 8,
    'Service `billing` has endpoints but still does not answer. Fix it without changing port 80.',
    'a request from `client` to `http://billing` works.',
    'kubectl describe svc billing',
    'The endpoints show which container port is being used.',
    [('Debug Services', K + 'tasks/debug/debug-application/debug-service/')],
    'kubectl patch service billing --type=json -p \'[{"op":"replace","path":"/spec/ports/0/targetPort","value":80}]\'\n' + retry('kubectl exec client -- wget -T 3 -qO /dev/null http://billing'),
    [field('Service', 'billing', ['spec', 'ports', 0, 'port'], 80), field('Service', 'billing', ['spec', 'ports', 0, 'targetPort'], 80), http('client', 'http://billing')],
    f'''
## Là gì

`targetPort` là cổng **container thật sự lắng nghe**. Sai cổng thì endpoint vẫn có (vì selector đúng) nhưng kết nối bị từ chối.

## Lệnh và YAML mẫu

```bash
kubectl describe svc billing       # TargetPort, Endpoints: 10.x:8080
kubectl get pod -l app=billing -o jsonpath='{{.items[0].spec.containers[0].ports}}'
kubectl edit svc billing
```

`targetPort` có thể là **tên** cổng đã khai trong container (`ports: - name: http`), khi đó đổi số cổng không phải sửa Service.

## Lỗi hay gặp

- Tin vào `containerPort` khai trong YAML: nó chỉ là khai báo; cổng thật do ứng dụng quyết định.

## Mẹo thi

Thử thẳng vào IP Pod (`wget http://<podIP>:80`) để biết lỗi ở app hay ở Service. Xem [Debug Services]({K}tasks/debug/debug-application/debug-service/).
''')

ch.lesson('Names inside the cluster', 10,
    'From Pod `client`, resolve the full DNS name of Service `catalog` and save the output to `answers/25-04-dns.txt`.',
    'the file shows the fully qualified name of the Service.',
    'cat answers/25-04-dns.txt',
    'The full name is `<service>.<namespace>.svc.cluster.local`.',
    [('DNS for Services and Pods', DNS)],
    'kubectl exec client -- nslookup catalog.cka-d25.svc.cluster.local > answers/25-04-dns.txt\ncat answers/25-04-dns.txt',
    [has('25-04-dns.txt', 'catalog.cka-d25.svc.cluster.local', 'Address')],
    f'''
## Là gì

**CoreDNS** trong `kube-system` cấp tên cho mọi Service. Pod gọi nhau bằng tên, không bằng IP.

| Gọi từ đâu | Viết gì |
|---|---|
| cùng namespace | `catalog` |
| namespace khác | `catalog.cka-d25` |
| đầy đủ (FQDN) | `catalog.cka-d25.svc.cluster.local` |

## Lệnh và YAML mẫu

```bash
kubectl exec client -- nslookup catalog
kubectl exec client -- cat /etc/resolv.conf     # search domain
kubectl -n kube-system get pods -l k8s-app=kube-dns
kubectl -n kube-system get configmap coredns -o yaml
```

## Lỗi hay gặp

- Gọi tên ngắn từ namespace khác: không phân giải được.
- DNS chết thì mọi thứ "không kết nối được": thử bằng ClusterIP để phân biệt.

## Mẹo thi

Image `busybox` có `nslookup`; `nginx` thì không. Xem [DNS for Services and Pods]({DNS}).
''')

ch.lesson('Open a port on every node', 8,
    'Expose Deployment `web` as a NodePort Service `web-np` on node port `30090`.',
    'the Service is a NodePort on 30090 and reaches the `web` Pods.',
    'kubectl get svc web-np\nkubectl get nodes -o wide',
    'Generate YAML from `expose --type=NodePort`, then set `nodePort`.',
    [('Type NodePort', SVC + '#type-nodeport')],
    apply('''
apiVersion: v1
kind: Service
metadata:
  name: web-np
spec:
  type: NodePort
  selector: {app: web}
  ports:
  - {port: 80, targetPort: 80, nodePort: 30090}'''),
    [field('Service', 'web-np', ['spec', 'type'], 'NodePort'), field('Service', 'web-np', ['spec', 'ports', 0, 'nodePort'], 30090),
     field('Service', 'web-np', ['spec', 'selector', 'app'], 'web'), http('client', 'http://web-np')],
    f'''
## Là gì

**NodePort** mở cùng một cổng (30000–32767) trên **mọi node**, để gọi vào cluster từ bên ngoài: `http://<IP node>:<nodePort>`. Nó vẫn có ClusterIP như thường.

## Lệnh và YAML mẫu

```bash
kubectl expose deployment web --name=web-np --type=NodePort --port=80 $do > np.yaml
```

```yaml
spec:
  type: NodePort
  ports:
  - port: 80
    targetPort: 80
    nodePort: 30090      # bỏ trống thì được cấp ngẫu nhiên
```

## Lỗi hay gặp

- Chọn cổng ngoài dải 30000–32767: bị từ chối.
- Cổng đã có Service khác dùng.

## Mẹo thi

`expose` không có cờ đặt `nodePort`, phải sửa YAML. Xem [Type NodePort]({SVC}#type-nodeport).
''')

ch.lesson('A real load balancer address', 10,
    'Expose Deployment `web` as a `LoadBalancer` Service named `web-lb` on port 80.',
    'the Service receives an external IP and answers on it.',
    'kubectl get svc web-lb',
    'Set `--type=LoadBalancer`. The lab runs MetalLB, which assigns the address.',
    [('Type LoadBalancer', SVC + '#loadbalancer')],
    'kubectl expose deployment web --name=web-lb --type=LoadBalancer --port=80\nkubectl wait --for=jsonpath=\'{.status.loadBalancer.ingress[0].ip}\' service/web-lb --timeout=120s\nsleep 5',
    [field('Service', 'web-lb', ['spec', 'type'], 'LoadBalancer'),
     {'type': 'service_http', 'name': 'web-lb', 'pod': 'client', 'external': True, 'contains': WELCOME}],
    f'''
## Là gì

`type: LoadBalancer` xin một IP bên ngoài. Trên cloud, nhà cung cấp tạo load balancer thật; cluster tự dựng cần thêm một thành phần như **MetalLB**. Không có thì `EXTERNAL-IP` đứng ở `<pending>` mãi.

Ba loại lồng nhau: NodePort gồm cả ClusterIP, và LoadBalancer gồm cả NodePort.

## Lệnh và YAML mẫu

```bash
kubectl expose deployment web --name=web-lb --type=LoadBalancer --port=80
kubectl get svc web-lb -w
```

## Lỗi hay gặp

- Chờ IP trên cluster không có bộ cấp IP.

## Mẹo thi

`externalTrafficPolicy: Local` giữ IP nguồn của client. Xem [LoadBalancer]({SVC}#loadbalancer).
''')

ch.lesson('Headless Services', 10,
    'Create a headless Service `web-headless` for Deployment `web`, then save the result of resolving it from `client` to `answers/25-07-headless.txt`.',
    'the Service has no cluster IP and the file lists the DNS answer.',
    'cat answers/25-07-headless.txt',
    '`clusterIP: None`.',
    [('Headless Services', SVC + '#headless-services')],
    'kubectl expose deployment web --name=web-headless --port=80 --cluster-ip=None\nsleep 5\n' + retry('kubectl exec client -- nslookup web-headless.cka-d25.svc.cluster.local > answers/25-07-headless.txt'),
    [field('Service', 'web-headless', ['spec', 'clusterIP'], 'None'), has('25-07-headless.txt', 'web-headless', 'Address')],
    f'''
## Là gì

**Headless Service** (`clusterIP: None`) không chia tải. DNS trả thẳng **IP của từng Pod**. Dùng khi client cần biết từng thành viên, ví dụ database có nhiều bản (StatefulSet, Chương 6).

## Lệnh và YAML mẫu

```bash
kubectl expose deployment web --name=web-headless --port=80 --cluster-ip=None
kubectl exec client -- nslookup web-headless
```

```yaml
spec:
  clusterIP: None
  selector: {{app: web}}
  ports:
  - port: 80
```

Hai biến thể khác: **ExternalName** (bí danh DNS tới tên bên ngoài) và Service **không có selector** (bạn tự viết EndpointSlice trỏ ra ngoài).

## Lỗi hay gặp

- Đổi Service thường thành headless: `clusterIP` bất biến, phải xóa rồi tạo lại.

## Mẹo thi

Xem [Headless Services]({SVC}#headless-services).
''')

ch.lesson('Deny all incoming traffic', 12,
    'Create a NetworkPolicy so that **no** Pod can connect to the Pods labelled `app=closed`.',
    'Pod `stranger` can no longer reach Service `closed`.',
    'kubectl exec stranger -- wget -T 3 -qO- http://closed',
    'Select the Pods, list `Ingress` in `policyTypes`, and give no rules.',
    [('Network policies', NP)],
    apply('''
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: closed-deny
spec:
  podSelector:
    matchLabels: {app: closed}
  policyTypes: [Ingress]''', 'sleep 5'),
    [ready('Pod', 'closed'), blocked('stranger', 'closed'), blocked('friend', 'closed')],
    f'''
## Là gì

Mặc định mọi Pod nói chuyện được với mọi Pod. **NetworkPolicy** là tường lửa theo label. Khi một Pod được ít nhất một policy chọn theo hướng nào, hướng đó **chỉ còn** những gì policy cho phép.

| Tình huống | Traffic vào Pod |
|---|---|
| Không có policy nào | cho tất cả |
| Có policy, không có rule | cấm tất cả |
| Policy có rule | chỉ cho đúng rule |

## Lệnh và YAML mẫu

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: closed-deny
spec:
  podSelector:              # áp cho Pod nào; {{}} là tất cả trong namespace
    matchLabels: {{app: closed}}
  policyTypes: [Ingress]
```

```bash
kubectl get netpol
kubectl describe netpol closed-deny
```

## Lỗi hay gặp

- CNI không hỗ trợ thì policy bị bỏ qua (cluster lab dùng Calico, có hỗ trợ).
- Không có lệnh `create networkpolicy`: phải copy YAML.

## Mẹo thi

Copy mẫu từ [Network Policies]({NP}), phần "default deny".
''')

ch.lesson('Allow only the right client', 12,
    'Only Pods labelled `role=friend` may connect to the Pods labelled `app=vault`, on TCP port 80.',
    '`friend` reaches Service `vault` and `stranger` does not.',
    'kubectl exec friend -- wget -T 3 -qO- http://vault\nkubectl exec stranger -- wget -T 3 -qO- http://vault',
    'One ingress rule with a `from.podSelector` and `ports`.',
    [('Network policies', NP)],
    apply('''
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: vault-allow
spec:
  podSelector:
    matchLabels: {app: vault}
  policyTypes: [Ingress]
  ingress:
  - from:
    - podSelector:
        matchLabels: {role: friend}
    ports:
    - {protocol: TCP, port: 80}''', 'sleep 5'),
    [http('friend', 'http://vault'), blocked('stranger', 'vault')],
    f'''
## Là gì

Rule `ingress.from` liệt kê nguồn được phép, `ports` giới hạn cổng.

| Nguồn | Chọn gì |
|---|---|
| `podSelector` | Pod trong cùng namespace |
| `namespaceSelector` | mọi Pod của namespace khớp label |
| `ipBlock` | dải IP |

## Lệnh và YAML mẫu

```yaml
  ingress:
  - from:
    - namespaceSelector:          # HOẶC
        matchLabels: {{team: a}}
    - podSelector:
        matchLabels: {{role: friend}}
```

```yaml
  - from:
    - namespaceSelector:          # VÀ (chung một phần tử, không có dấu - thứ hai)
        matchLabels: {{team: a}}
      podSelector:
        matchLabels: {{role: friend}}
```

## Lỗi hay gặp

- Thừa hoặc thiếu một dấu `-`: đổi "VÀ" thành "HOẶC". Đây là bẫy kinh điển.

## Mẹo thi

Sau khi viết, thử cả nguồn được phép và nguồn bị cấm. Xem [Network Policies]({NP}).
''')

ch.lesson('Restrict outgoing traffic', 12,
    'Pods labelled `app=sender` may only make outgoing connections to DNS (UDP and TCP 53) and to Pods labelled `app=catalog` on port 80.',
    '`sender` still reaches `http://catalog` but no longer `http://other`.',
    'kubectl exec sender -- wget -T 3 -qO- http://catalog\nkubectl exec sender -- wget -T 3 -qO- http://other',
    'An egress policy that forgets DNS breaks every name lookup.',
    [('Network policies', NP)],
    apply('''
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: sender-egress
spec:
  podSelector:
    matchLabels: {app: sender}
  policyTypes: [Egress]
  egress:
  - ports:
    - {protocol: UDP, port: 53}
    - {protocol: TCP, port: 53}
  - to:
    - podSelector:
        matchLabels: {app: catalog}
    ports:
    - {protocol: TCP, port: 80}''', 'sleep 5'),
    [http('sender', 'http://catalog'), blocked('sender', 'other')],
    f'''
## Là gì

**Egress** là chiều đi ra. Đã giới hạn egress thì phải nhớ mở **DNS**, nếu không tên không phân giải được và mọi thứ có vẻ hỏng.

## Lệnh và YAML mẫu

```yaml
spec:
  podSelector:
    matchLabels: {{app: sender}}
  policyTypes: [Egress]
  egress:
  - ports:                     # rule 1: DNS tới bất kỳ đâu
    - {{protocol: UDP, port: 53}}
    - {{protocol: TCP, port: 53}}
  - to:                        # rule 2: tới catalog cổng 80
    - podSelector:
        matchLabels: {{app: catalog}}
    ports:
    - {{protocol: TCP, port: 80}}
```

## Lỗi hay gặp

- Quên DNS.
- Gộp `to` và cổng 53 vào một rule: chỉ cho DNS tới catalog.

## Mẹo thi

Mỗi phần tử của `egress` là một rule độc lập. Xem [Network Policies]({NP}).
''')

ch.lesson('Route HTTP with Ingress', 12,
    'Create Ingress `shop-ingress` with class `cka-traefik` that sends host `shop.local`, path `/`, to Service `catalog` port 80.',
    'a request with `Host: shop.local` to the controller returns the page.',
    f'kubectl exec client -- wget -qO- --header="Host: shop.local" {CONTROLLER}',
    '`kubectl create ingress` accepts `--class` and `--rule="host/path*=service:port"`.',
    [('Ingress', ING)],
    'kubectl create ingress shop-ingress --class=cka-traefik --rule="shop.local/*=catalog:80"\n' + retry(f'kubectl exec client -- wget -T 3 -qO /dev/null --header="Host: shop.local" {CONTROLLER}'),
    [field('Ingress', 'shop-ingress', ['spec', 'ingressClassName'], 'cka-traefik'),
     resource('Ingress', 'shop-ingress', {'spec': {'rules': [{'host': 'shop.local', 'http': {'paths': [{'backend': {'service': {'name': 'catalog', 'port': {'number': 80}}}}]}}]}}),
     http('client', CONTROLLER, 'shop.local')],
    f'''
## Là gì

Service chia tải ở tầng TCP. **Ingress** định tuyến **HTTP** theo tên miền và đường dẫn, nhiều ứng dụng dùng chung một cửa vào. Object Ingress chỉ là quy tắc; phải có **Ingress controller** (lab dùng Traefik) thực thi nó.

Request đi từ client tới ingress controller; controller đọc header `Host: shop.local` rồi chuyển tới Service `catalog` và Pod phía sau.

## Lệnh và YAML mẫu

```bash
kubectl get ingressclass
kubectl create ingress shop-ingress --class=cka-traefik --rule="shop.local/*=catalog:80"
```

```yaml
spec:
  ingressClassName: cka-traefik
  rules:
  - host: shop.local
    http:
      paths:
      - path: /
        pathType: Prefix       # hoặc Exact
        backend:
          service:
            name: catalog
            port: {{number: 80}}
  tls:
  - hosts: [shop.local]
    secretName: shop-tls
```

## Lỗi hay gặp

- Quên `ingressClassName`: không controller nào nhận.
- `/*` trong `--rule` nghĩa là Prefix; không có `*` là Exact.

## Mẹo thi

Dùng lệnh `create ingress`, nhanh và đúng cấu trúc. Xem [Ingress]({ING}).
''')

ch.lesson('Route HTTP with Gateway API', 15,
    'Create Gateway `shop-gw` (class `cka-traefik`, HTTP listener named `http` on port `8000`, hostname `gw.local`) and HTTPRoute `shop-route` sending `gw.local` to Service `catalog` port 80.',
    'the route is accepted and a request with `Host: gw.local` returns the page.',
    f'kubectl get gateway,httproute\nkubectl exec client -- wget -qO- --header="Host: gw.local" {CONTROLLER}',
    'The route names its Gateway in `parentRefs`.',
    [('Gateway API', GW), ('HTTPRoute', 'https://gateway-api.sigs.k8s.io/api-types/httproute/')],
    apply('''
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: shop-gw
spec:
  gatewayClassName: cka-traefik
  listeners:
  - {name: http, port: 8000, protocol: HTTP, hostname: gw.local}
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: shop-route
spec:
  parentRefs:
  - {name: shop-gw, sectionName: http}
  hostnames: [gw.local]
  rules:
  - matches:
    - path: {type: PathPrefix, value: /}
    backendRefs:
    - {name: catalog, port: 80}''', retry(f'kubectl exec client -- wget -T 3 -qO /dev/null --header="Host: gw.local" {CONTROLLER}')),
    [field('Gateway', 'shop-gw', ['spec', 'gatewayClassName'], 'cka-traefik'), {'type': 'route_conditions', 'name': 'shop-route', 'gateway': 'shop-gw'},
     http('client', CONTROLLER, 'gw.local')],
    f'''
## Là gì

**Gateway API** là thế hệ sau của Ingress, tách vai trò rõ ràng:

| Object | Ai quản lý | Nội dung |
|---|---|---|
| GatewayClass | hạ tầng | controller nào |
| Gateway | người vận hành cluster | cổng, giao thức, TLS |
| HTTPRoute | đội ứng dụng | quy tắc định tuyến |

## Lệnh và YAML mẫu

```yaml
kind: Gateway
spec:
  gatewayClassName: cka-traefik
  listeners:
  - {{name: http, port: 8000, protocol: HTTP, hostname: gw.local}}
---
kind: HTTPRoute
spec:
  parentRefs:
  - {{name: shop-gw}}
  hostnames: [gw.local]
  rules:
  - backendRefs:
    - {{name: catalog, port: 80}}
```

```bash
kubectl describe httproute shop-route      # Accepted, ResolvedRefs
```

## Lỗi hay gặp

- Hostname của route không nằm trong hostname của listener: route không được nhận.
- `port` của listener không khớp cổng controller đang mở (ở lab là 8000).

## Mẹo thi

Đề cho phép mở [gateway-api.sigs.k8s.io](https://gateway-api.sigs.k8s.io/api-types/httproute/). Xem thêm [Gateway API]({GW}).
''')

ch.lesson('Chapter challenge', 20,
    'In `cka-d25`: 1) expose Pod `final-api` as ClusterIP Service `final-svc`, port `8080` to container port 80. 2) Fix Service `final-db`. 3) Only Pods labelled `app=final-api` may connect to Pods labelled `app=final-db`.',
    '`client` reaches `final-svc:8080`, `final-api` reaches `final-db`, and `stranger` does not reach `final-db`.',
    '', 'Every step is covered by an earlier lesson of this chapter.',
    [('Service', SVC), ('Network policies', NP)],
    'kubectl wait --for=condition=Ready pod/final-api pod/final-db --timeout=180s\nkubectl expose pod final-api --name=final-svc --port=8080 --target-port=80\nkubectl set selector service/final-db app=final-db\n' + apply('''
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: final-db-allow
spec:
  podSelector:
    matchLabels: {app: final-db}
  policyTypes: [Ingress]
  ingress:
  - from:
    - podSelector:
        matchLabels: {app: final-api}''', 'sleep 5', retry('kubectl exec client -- wget -T 3 -qO /dev/null http://final-svc:8080')),
    [http('client', 'http://final-svc:8080'), field('Service', 'final-db', ['spec', 'selector', 'app'], 'final-db'),
     curl('final-api', 'http://final-db'), blocked('stranger', 'final-db')],
    f'''
## Là gì

Bài tổng hợp, không hướng dẫn từng bước.

## Lệnh và YAML mẫu

| Cần làm | Từ khóa |
|---|---|
| Đưa Pod ra Service | `expose`, `port`, `targetPort`, `--type` |
| Gỡ lỗi Service | selector, EndpointSlice, targetPort |
| DNS | `<svc>.<ns>.svc.cluster.local` |
| Tường lửa | NetworkPolicy: `podSelector`, `ingress.from`, `egress.to` |
| HTTP | Ingress, Gateway + HTTPRoute |

## Lỗi hay gặp

- Viết policy xong không thử chiều bị cấm.

## Mẹo thi

Xem [Service]({SVC}) và [Network Policies]({NP}).
''')

ch.setup_before = 'bash "$ROOT/cluster/network-addons.sh"'
ch.seed(deployment('web'), deployment('orders'), service('orders', 'order'), deployment('billing'), service('billing', 'billing', 80, 8080),
        deployment('catalog'), service('catalog', 'catalog'),
        pod('client', {'role': 'client'}, 'busybox:1.36'), pod('friend', {'role': 'friend'}, 'busybox:1.36'),
        pod('stranger', {'role': 'stranger'}, 'busybox:1.36'), pod('sender', {'app': 'sender'}, 'busybox:1.36'),
        pod('closed', {'app': 'closed'}), service('closed', 'closed'), pod('other', {'app': 'other'}), service('other', 'other'), pod('vault', {'app': 'vault'}), service('vault', 'vault'),
        pod('final-api', {'app': 'final-api'}), pod('final-db', {'app': 'final-db'}), service('final-db', 'database'))

if __name__ == '__main__':
    ch.write()
