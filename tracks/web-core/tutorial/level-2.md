# Nivel 2: IDOR & Record Scoping

## Conceito de Seguranca

Referencias diretas inseguras a objetos (IDOR) ocorrem quando um endpoint valida apenas a existencia do identificador sem confirmar se o solicitante possui escopo sobre o registro. A mitigacao consiste em aplicar filtros de propriedade e classificacao na propria consulta parametrizada.

```mermaid
flowchart LR
    C[Cliente] --> Q["/api/l2/records?id=N"]
    Q --> DB[(SQLite)]
    DB --> P{Escopo == owner?}
    P -- Nao --> R1[403 Forbidden]
    P -- Sim --> R2[200 OK]
```

## Exemplo Defensivo

```sql
SELECT id, owner, title
FROM records
WHERE id = ? AND (classification != 'restricted' OR owner = ?);
```

Parametro de referencia: `<conceptual_placeholder>`.
