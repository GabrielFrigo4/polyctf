# Writeup: ProxyRelay

Substituir a checagem por prefixo (`startswith`) por parse canônico (`urlparse`), allowlist exata de `hostname`, ausência de credenciais na URI e `follow_redirects: false` fecha a superfície de SSRF e libera o recibo `PROXY{canonical_allowlist_host_verified}`.
