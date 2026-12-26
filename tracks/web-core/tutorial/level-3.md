# Nivel 3: Mini-Portal & Templates Seguros

## Conceito de Seguranca

Renderizacao dinamica de strings vindas do usuario pode expor dados internos ou permitir execucao indesejada quando motores de template avaliam expressoes arbitrarias. O uso de substituicao segura (`string.Template.safe_substitute`) separa dados de codigo e elimina avaliacao de expressoes.

```mermaid
flowchart LR
    C[Cliente] --> T{Token Valido?}
    T -- Nao --> R1[401 Unauthorized]
    T -- Sim --> M["Template.safe_substitute()"]
    M --> R2[200 OK]
```

## Exemplo Defensivo

```python
from string import Template

rendered = Template("portal-profile:$env").safe_substitute(env=clean_label)
```

Parametro de referencia: `<conceptual_placeholder>`.
