# PolyCTF Homepage (`ctf.gabrielfrigo.dev.br`)

Landing page estática versionada no próprio repositório do PolyCTF para deploy na VPS Alpine com Caddy.

- Navegadores (`Accept: text/html`) recebem `index.html`.
- `curl -fsSL https://ctf.gabrielfrigo.dev.br | sh` recebe `install.sh`.
- `irm https://ctf.gabrielfrigo.dev.br | iex` recebe `install.ps1`.
