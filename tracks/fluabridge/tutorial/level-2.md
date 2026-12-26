# Walkthrough — FluaBridge Nivel 2

```mermaid
flowchart LR
    A[jail.conf] --> B[Parametros canonicos]
    B --> C[/api/jail/manifest]
    C --> D[Flag L2]
```

## Passos

1. Confirme o nome da Jail e o caminho canonico em `leaks/jail.conf`.
2. Consulte o manifesto permitido:

```sh
curl "http://127.0.0.1:8510/api/jail/manifest?jail=bridge0&path=etc/bridge/policy.conf"
```

3. Sempre normalize caminhos com `Path.resolve()` e valide prefixo com `is_relative_to()`.
