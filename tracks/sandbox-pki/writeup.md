# Writeup — s2-sandbox-pki (Trust Vault)

- **Nivel 1:** Cada familia POSIX organiza seu trust store de modo distinto; erros de SAN e cadeia quebram validacao real.
- **Nivel 2:** Montagens gravaveis, sockets expostos ou mapeamento de UID incorreto anulam o isolamento de containers, Jails ou Zones.
- **Nivel 3:** Em mTLS, aceitar certificados fora da CA interna ou deixar chaves privadas legiveis compromete a autenticacao mutua.
- **Nivel 4:** Padronizar TLS 1.2/1.3, volumes somente leitura e rotacao periodica de certificados fecha o ciclo de confianca.
