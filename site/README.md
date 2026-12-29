# PolyCTF Homepage (`ctf.gabrielfrigo.dev.br`)

Landing page estática versionada no próprio repositório do PolyCTF para deploy na VPS Alpine com Caddy (`Caddyfile.snippet`).

---

## Rotas e Negociação HTTP (RFC 9110)

- Navegadores (`/` com `Accept: text/html`) recebem `index.html`.
- `curl -fsSL https://ctf.gabrielfrigo.dev.br | sh` recebe `install.sh` na rota negociada `/` (fallback sem `Accept: text/html` nem `User-Agent` PowerShell).
- `irm https://ctf.gabrielfrigo.dev.br/ps1 | iex` é o comando canônico exibido em `index.html`: a rota `/ps1` reescreve diretamente para `install.ps1` (`text/plain; charset=utf-8`), sem depender de `User-Agent` ou `Accept`.
- `irm https://ctf.gabrielfrigo.dev.br | iex` também é suportado pela rota negociada `/` no Caddy, que identifica `User-Agent` compatível com `PowerShell` ou `WindowsPowerShell` (`@wants_ps1`) e reescreve para `install.ps1`.
- Rotas diretas para inspeção ou download: `/install.sh` (`text/x-shellscript; charset=utf-8`) e `/install.ps1` (`text/plain; charset=utf-8`).
