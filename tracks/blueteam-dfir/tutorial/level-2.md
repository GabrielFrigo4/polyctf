# Nivel 2: Deteccao de Persistencia em Daemons

## Conceito de Seguranca

Mecanismos de persistencia geralmente se diferenciam do inventario de linha de base por novas unidades, timers ou manifestos fora do padrao. Comparar periodicamente o estado ativo contra uma baseline assinada acelera a deteccao.

```mermaid
flowchart LR
    B[Inventario Baseline] --> D[Diff de Unidades]
    A[Unidades Ativas] --> D
    D --> AL[Alerta de Persistencia]
```

## Exemplo Defensivo

```sh
diff -u baseline_units.txt current_units.txt
```

Parametro de referencia: `<conceptual_placeholder>`.
