# Tutorial — Nível 2: Leitura de Artefato e Almanaque

O segundo nível utiliza o mesmo serviço na porta `8091` para demonstrar descoberta de artefatos públicos e uso do Fichário/Almanaque.

## Fluxo de Resolução

```mermaid
flowchart LR
    A[Consultar Almanaque] --> B[GET /status.txt em 127.0.0.1:8091]
    B --> C[Extrair artifact_flag]
    C --> D[Submeter flag2.txt]
```

## Passo a Passo

1. Abra o `almanac.md` e os arquivos de `leaks/` no Fichário.
2. Consulte o endpoint `/status.txt`:

```sh
curl -s http://127.0.0.1:8091/status.txt
```

3. Extraia o valor de `artifact_flag=POLYCTF{...}` e submeta como flag do Nível 2.
