# Almanaque Técnico: Operações Web e Binárias

Manual genérico de referência sem spoilers literais.

## Consultas HTTP e Parâmetros

Use `curl` para inspecionar cabeçalhos, códigos de status e corpo de resposta:

```sh
curl -sS -i "http://127.0.0.1:8080/items?filter=sample"
```

## Inspeção de SQLite Local

Para listar tabelas e consultar registros de um banco genérico `example.db`:

```sh
sqlite3 example.db ".tables"
sqlite3 example.db "SELECT id, label FROM records LIMIT 5;"
```

## Análise de Binários Unix

Inspecione símbolos, mitigações e strings em um executável qualquer:

```sh
file ./sample_bin
nm ./sample_bin | head -n 20
strings ./sample_bin | head -n 20
```
