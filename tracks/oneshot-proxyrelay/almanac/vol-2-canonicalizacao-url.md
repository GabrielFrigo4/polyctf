# Volume 2: Canonicalização de URLs

Comparações textuais simples como `startswith()` falham diante de credenciais embutidas (`user@host`), subdomínios falsos (`hooks.internal.local.evil`) ou portas inesperadas. Sempre extraia `scheme`, `hostname` e `port` via parser oficial e compare contra uma allowlist exata.
