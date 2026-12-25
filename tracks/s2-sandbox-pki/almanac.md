# Almanaque: Trust Stores e mTLS

- **CA Bundles por SO**: `/etc/ssl/certs/ca-certificates.crt` (Debian/Alpine), `/etc/pki/tls/certs/ca-bundle.crt` (Rocky), `/etc/ssl/cert.pem` (FreeBSD/OpenBSD), `/etc/openssl/certs` (NetBSD).
- **Chaves privadas**: sempre `0600` ou `0640`, montadas como `:ro` (`nullfs ro`, `lofs ro`).
- **Política TLS**: exija TLS 1.2/1.3 mínimo, validação estrita de SAN e rotação automatizada.
