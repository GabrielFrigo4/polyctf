# Tutorial — Nível 3: Análise de Binário C11 & Mitigações

O serviço nativo `meridian_svc.c` valida um token de auditoria por checksum e exibe o perfil de mitigações do sistema operacional atual.

## Fluxo de Resolução

```mermaid
flowchart LR
    A[Compilar meridian_svc.c] --> B[Executar --profile]
    B --> C[Inspecionar token_checksum]
    C --> D[Passar MERIDIAN-AUDIT-2026]
    D --> E[Capturar flag3.txt]
```

## Passo a Passo

1. Compile e verifique o perfil de mitigações:

```sh
cc -O2 -Wall -Wextra level3_bin/meridian_svc.c -o /tmp/meridian_svc
/tmp/meridian_svc --profile
```

2. Um token inválido retorna erro sem vazar a flag:

```sh
/tmp/meridian_svc WRONG-TOKEN
```

3. Forneça o token válido para liberar `flag3.txt`:

```sh
/tmp/meridian_svc MERIDIAN-AUDIT-2026
```
