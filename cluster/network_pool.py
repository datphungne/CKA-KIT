"""Select an unused IPv4 range inside the dedicated Docker kind network."""
import ipaddress
import json
import sys


def select_pool(network):
    if network.get('Name') != 'kind':
        raise ValueError('Expected Docker network kind')
    configs = network['IPAM']['Config']
    subnet = next(ipaddress.ip_network(c['Subnet']) for c in configs if ':' not in c['Subnet'])
    used = {ipaddress.ip_address(c['IPv4Address'].split('/')[0])
            for c in network.get('Containers', {}).values() if c.get('IPv4Address')}
    used.update(ipaddress.ip_address(c['Gateway']) for c in configs if c.get('Gateway') and ':' not in c['Gateway'])
    # Never allocate the subnet or broadcast address. Leave a margin for new kind nodes.
    for offset in range(32, min(subnet.num_addresses - 1, 256), 16):
        end = subnet.broadcast_address - offset
        start = end - 7
        if start > subnet.network_address and not any(start <= a <= end for a in used):
            return f'{start}-{end}'
    raise ValueError('No free eight-address range available in kind IPv4 subnet')


if __name__ == '__main__':
    print(select_pool(json.load(sys.stdin)[0]))
