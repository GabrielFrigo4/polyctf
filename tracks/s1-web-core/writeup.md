# Writeup — s1-web-core (Glass Console)

- **Nivel 1 (Auth Header):** Confiar em cabecalhos enviados pelo cliente quebra o limite de autorizacao. Correcao: usar sessao assinada ou opaca verificada no servidor.
- **Nivel 2 (IDOR & Diagnostico):** Buscas por ID sem filtro de proprietario expoem registros restritos; funcoes de diagnostico exigem validacao estrita de parametros.
- **Nivel 3 (Mini-Portal):** A combinacao de pequenas falhas de configuracao e autorizacao compromete o fluxo inteiro mesmo em container de sistema.
- **Nivel 4 (Hardening):** Banco SQLite fora de `/tmp`, consultas parametrizadas, permissoes `0640` e validacao de escopo em todas as rotas.
