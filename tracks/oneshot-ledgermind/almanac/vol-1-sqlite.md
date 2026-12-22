# Almanaque Técnico — Volume 1: SQLite e UNION

Manual genérico sem spoilers literais.

## Estruturas de Metadados

Em qualquer banco SQLite, a tabela de catálogo `sqlite_master` descreve tabelas e colunas:

```sql
SELECT name, sql FROM sqlite_master WHERE type = 'table';
```

## Combinação de Consultas com `UNION SELECT`

Quando duas consultas retornam o mesmo número de colunas, `UNION SELECT` concatena os resultados:

```sql
SELECT col_a, col_b FROM items WHERE category = 'books'
UNION SELECT title, summary FROM notes;
```
