# Dossiê de Pré-Invasão: Operation Meridian

**Alvo:** Meridian Logistics (portal interno de inventário e daemon auxiliar de telemetria).
**Objetivo:** Progredir da borda web (`1.1`) até o serviço interno (`1.2`) e auditar o binário de manutenção (`1.3`).

## Inteligência Coletada

- Um desenvolvedor deixou um trecho da API de consulta em `leaks/meridian_excerpt.txt`.
- O banco de sementes indica separação entre registros públicos e notas operacionais.
- O serviço binário `meridian_svc` roda em múltiplas plataformas Unix com diferentes perfis de mitigação.
