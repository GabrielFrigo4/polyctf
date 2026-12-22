# Writeup: LedgerMind (Auditoria Fantasma)

1. A rota `/api/metrics?plan=` concatena o parâmetro diretamente em uma string SQL no SQLite.
2. Injetando `' UNION SELECT record_key, record_value FROM internal_audit --`, a resposta retorna o registro `audit_receipt` contendo o token diegético `LEDGER{...}`.
3. **Remediação:** usar consulta parametrizada (`WHERE plan = ?`) com tupla de argumentos.
