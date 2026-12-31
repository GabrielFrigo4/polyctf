# PolyCTF Homepage (`ctf.gabrielfrigo.dev.br`)

Landing page estática e artefatos de bootstrap versionados em `Training/PolyCTF/site/`, publicados em arquitetura **Static-First no GitHub Pages** (`.github/workflows/pages.yml`).

---

## Comandos de Instalação Oficiais

Endpoints estáticos explícitos publicados na raiz do GitHub Pages (a partir de `scripts/install.sh` em LF e `scripts/install.ps1`):

- **POSIX (Linux, FreeBSD, OpenBSD, NetBSD, illumos, macOS):** `curl -fsSL https://ctf.gabrielfrigo.dev.br/install.sh | sh`
- **Windows (PowerShell):** `irm https://ctf.gabrielfrigo.dev.br/install.ps1 | iex` (alias mantido: `/ps1`).

## Referência Opcional de Self-Hosting (`Caddyfile.snippet`)

O arquivo `Caddyfile.snippet` permanece versionado apenas como referência opcional para quem desejar servir o site via VPS Alpine + Caddy com negociação RFC 9110 na rota `/` (`Accept: text/html` → `index.html`, `User-Agent` PowerShell → `install.ps1`, fallback CLI → `install.sh`), `/install.sh` (`text/x-shellscript; charset=utf-8`) e `/install.ps1` / `/ps1` (`text/plain; charset=utf-8`).
