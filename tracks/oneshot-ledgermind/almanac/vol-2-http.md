# Almanaque Técnico — Volume 2: Requisições HTTP

Manual genérico sem spoilers literais.

## Enviando Query Strings Codificadas

Com `curl --get --data-urlencode`, você evita erros de escape em espaços e aspas:

```sh
curl -sS --get "http://127.0.0.1:8000/items" --data-urlencode "category=books"
```
