# Nivel 3: Binarios com Privilegio Especial

## Conceito de Seguranca

Reduzir o uso de bits SUID/SGID em favor de capabilities minimas e montar sistemas de arquivos temporarios com `nosuid` limita o alcance de falhas locais em binarios auxiliares.

```mermaid
flowchart LR
    B[Binario Auxiliar] --> C{Escopo Minimo?}
    C -- Sim --> M[Montagem nosuid]
```

## Exemplo Defensivo

```sh
mount -o remount,nosuid,noexec /tmp
```

Parametro de referencia: `<conceptual_placeholder>`.
