# Dossiê de Pré-Invasão: LedgerMind

**Contexto:** Em uma conversa de madrugada, seu amigo exibiu prints do painel do **LedgerMind** dizendo que o SaaS já passou de 10 mil assinantes pagos. Você desconfia que a tabela pública só mostra contas de demonstração.

## Inteligência Coletada

- O serviço escuta localmente em `/api/metrics?plan=pro`.
- Um trecho antigo do backend vazou em `leaks/app_excerpt.py`.
- A estrutura das tabelas do banco está registrada em `leaks/schema.sql`.

## Objetivo da Operação

Prove quais registros existem na tabela interna de auditoria e recupere o código diegético de recibo (`LEDGER{...}`).
