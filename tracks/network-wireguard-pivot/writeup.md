# Writeup — WireGuard Pivot

1. L1: `/api/tunnel/status?peer=peer-audit-netbsd-01`.
2. L2: `X-Transit-Iface: wg0` em `/api/firewall/check`.
3. L3: `/api/route/inspect?subnet=10.42.0.0/24`.
