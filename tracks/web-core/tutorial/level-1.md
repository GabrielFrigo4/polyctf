# Nivel 1: Recon & Auth Header

## Conceito de Seguranca

A autorizacao baseada apenas em cabecalhos HTTP enviados pelo cliente permite elevacao de privilegio quando o servidor nao vincula o papel a uma sessao autenticada. A defesa adequada exige derivar identidade e permissoes exclusivamente no lado do servidor a partir de tokens verificaveis.

```mermaid
flowchart LR
    C[Cliente] --> S[Servidor HTTP]
    S --> DB[(SQLite)]
    S --> V{Sessao Assinada?}
    V -- Nao --> R1[403 Forbidden]
    V -- Sim --> R2[200 OK]
```

## Exemplo Defensivo

```python
row = conn.execute(
    "SELECT username, role FROM accounts WHERE role = ?",
    (verified_session_role,),
).fetchone()
```

Parametro de referencia: `<conceptual_placeholder>`.
