# Nivel 1 — OpenRC & Runlevels Minimos

## Objetivo

Identificar a falha de sanitizacao em passo unico no leitor de arquivos `/etc/conf.d/<service>` exposto em `/api/openrc/conf`.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/openrc/conf?service=..."] --> B["replace('../', '')"]
    B --> C["posixpath.normpath('/etc/conf.d/' + s)"]
    C --> D{"Caminho resolvido?"}
    D -- "/etc/conf.d/svcapp" --> E["Configuracao publica"]
    D -- "/var/lib/polyctf/flag1.txt" --> F["Libera flag1.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8307/api/openrc/conf?service=svcapp"
```

## Mitigacao

Canonicalize caminhos com `realpath` / `Path.resolve()` e valide que o destino permanece dentro do diretorio base permitido (`relative_to`).
