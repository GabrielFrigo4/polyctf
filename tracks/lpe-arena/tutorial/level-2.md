# Nivel 2: Agendadores & Scripts de Manutencao

## Conceito de Seguranca

Tarefas agendadas executadas por contas privilegiadas dependem de permissoes restritas (`0750`) nos scripts e uso de caminhos absolutos para evitar substituicao indevida por usuarios locais.

```mermaid
flowchart LR
    CR[Cron / Timer] --> F{"Modo 0750 & PATH absoluto?"}
    F -- Nao --> R[Risco de Alteracao]
    F -- Sim --> OK[Execucao Segura]
```

## Exemplo Defensivo

```sh
chmod 0750 /usr/local/libexec/rotate-report.sh
```

Parametro de referencia: `<conceptual_placeholder>`.
