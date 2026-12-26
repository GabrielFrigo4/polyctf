# Nivel 4: Travas Operacionais & Hardening

## Conceito de Seguranca

Controles de auditoria devem validar integridade e autenticidade de sessao usando comparacao em tempo constante (`hmac.compare_digest`) para evitar forjamento e ataques de temporizacao. Combinar escopos restritos, permissoes `0640` e armazenamento fora de `/tmp` reduz a superficie residual.

```mermaid
flowchart LR
    C[Cliente] --> H[HMAC-SHA256 Check]
    H --> K{"compare_digest()?"}
    K -- Nao --> R1[403 Forbidden]
    K -- Sim --> R2[200 OK]
```

## Exemplo Defensivo

```python
import hmac
from hashlib import sha256

expected = hmac.new(secret, scope.encode("utf-8"), sha256).hexdigest()
if not hmac.compare_digest(provided_sig, expected):
    return 403
```

Parametro de referencia: `<conceptual_placeholder>`.
