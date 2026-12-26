# Nivel 1 — Contextos SELinux & Auditoria AVC

## Objetivo

Diagnosticar uma negacao AVC entre o dominio `httpd_t` e o tipo `var_lib_t` mantendo o SELinux em modo `enforcing`.

## Fluxo

```mermaid
flowchart LR
    A["GET /api/selinux/check"] --> B{"mode == enforcing?"}
    B -- "Nao" --> C["403 avc_denied"]
    B -- "Sim + bool correto" --> D["Libera flag1.txt"]
```

## Diagnostico

```sh
curl -s "http://127.0.0.1:8305/api/selinux/check?src=httpd_t&dst=var_lib_t&bool=httpd_read_user_content&mode=enforcing"
```

## Mitigacao

Prefira rotulagem precisa com `semanage fcontext` e `restorecon` em vez de desabilitar `enforcing`.
