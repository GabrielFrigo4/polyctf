# Writeup — FluaBridge

1. **Nivel 1**: Leia `leaks/bridge.lua` para obter `audit_token` (`flua-audit-readonly`) e envie `X-Bridge-Token` para `/api/config`.
2. **Nivel 2**: Leia `leaks/jail.conf` para confirmar `jail_name=bridge0` e `etc/bridge/policy.conf`, e consulte `/api/jail/manifest?jail=bridge0&path=etc/bridge/policy.conf`.
