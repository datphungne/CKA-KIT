"""Diagrams copied from kubernetes.io (CC BY 4.0) and the lessons that show them."""
ROOT = 'https://kubernetes.io/docs/'
BASICS = ROOT + 'tutorials/kubernetes-basics/'


def figure(name, page, alt):
    return f'![{alt}](/static/diagrams/{name})\n\n*Hình: [Kubernetes Documentation]({page}), CC BY 4.0.*'


ROLLING = [figure(f'module_06_rollingupdates{i}.svg', BASICS + 'update/update-intro/', f'Rolling update, bước {i}') for i in (1, 2, 3, 4)]
FIGURES = {
    '22.1': [figure('module_02_first_app.svg', BASICS + 'deploy-app/deploy-intro/', 'Deployment đưa ứng dụng lên một node')],
    '22.2': [figure(f'module_05_scaling{i}.svg', BASICS + 'scale/scale-intro/', alt) for i, alt in ((1, 'Trước khi scale: một Pod'), (2, 'Sau khi scale: nhiều Pod'))],
    '22.4': ROLLING,
    '23.7': [figure('pod.svg', ROOT + 'concepts/workloads/pods/pod-lifecycle/', 'Pod nhiều container dùng chung emptyDir')],
    '25.1': [figure('module_04_labels.svg', BASICS + 'expose/expose-intro/', 'Service chọn Pod bằng label'),
             figure('kubernetes-cluster-network.svg', ROOT + 'concepts/cluster-administration/networking/', 'Các dải mạng trong cluster')],
    '25.11': [figure('ingress.svg', ROOT + 'concepts/services-networking/ingress/', 'Ingress đưa traffic ngoài vào Service'),
              figure('ingressFanOut.svg', ROOT + 'concepts/services-networking/ingress/', 'Ingress chia traffic theo đường dẫn')],
    '25.12': [figure('gateway-kind-relationships.svg', ROOT + 'concepts/services-networking/gateway/', 'GatewayClass, Gateway và HTTPRoute'),
              figure('gateway-request-flow.svg', ROOT + 'concepts/services-networking/gateway/', 'Đường đi của một request qua Gateway')],
    '27.1': [figure('access-control-overview.svg', ROOT + 'concepts/security/controlling-access/', 'Các bước API server xử lý một request')],
    '28.1': [figure('kubernetes-cluster-architecture.svg', ROOT + 'concepts/architecture/', 'Control plane và các node')],
    '28.8': [figure('kubeadm-ha-topology-stacked-etcd.svg', ROOT + 'setup/production-environment/tools/kubeadm/ha-topology/', 'HA với etcd nằm cùng control plane')],
    '29.8': [figure('extension-points.png', ROOT + 'concepts/extend-kubernetes/', 'Các điểm mở rộng của Kubernetes')],
}


def place(exercise, knowledge):
    """Put a lesson's figures at the end of its first section."""
    if exercise not in FIGURES:
        return knowledge
    head, mark, tail = knowledge.partition('## Lệnh và YAML mẫu')
    return head + '\n\n'.join(FIGURES[exercise]) + '\n\n' + mark + tail
