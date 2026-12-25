# Volume 1: Sessões e Atributos de Cookies

Cookies trafegam em toda requisição HTTP para o domínio correspondente. Sem proteção adequada, o navegador ou scripts maliciosos podem ler ou alterar o conteúdo.

## Atributos essenciais

- **`HttpOnly`:** impede leitura via `document.cookie` no JavaScript.
- **`Secure`:** restringe o envio a conexões HTTPS.
- **`SameSite=Lax` ou `Strict`:** reduz risco de requisições cruzadas ([[CSRF]]).
