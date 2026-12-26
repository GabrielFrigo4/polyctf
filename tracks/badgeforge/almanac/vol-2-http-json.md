# Inspecionando Requisições JSON

Use `curl` para testar contratos de API localmente:

```sh
curl -sS -X POST http://127.0.0.1:8092/api/badge \
  -H 'Content-Type: application/json' \
  -d '{"name":"ana","role":"guest"}'
```
