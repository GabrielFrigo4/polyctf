# Dossiê Operacional: LedgerMind: Auditoria Fantasma

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `ledgermind` | **Modo:** `challenge` | **Dificuldade:** `easy` | **Runtime:** `incus`
> **Porta de Referência:** `8091` | **Foco Técnico:** `backend, logic` | **SOs Suportados:** `debian, alpine, freebsd`

## 1. Contexto de Inteligência

Um amigo lançou um SaaS financeiro com cara de startup pronta para rodada seed, gráficos limpos e promessa de métricas em tempo real. Mas os números exibidos no painel não fecham com o histórico que dorme dentro do SQLite. Mergulhe nos registros, separe contas reais de contas fantasma e recupere o código de auditoria escondido nas entrelinhas.

O aplicativo SaaS local (porta 8091) mantém registros de usuários, lançamentos e estados de conta em banco SQLite. O objetivo é apurar discrepâncias entre a camada de apresentação e a fonte de verdade.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase | Categoria    | Pontos | Objetivo Técnico                                                                                        |
| :---: | -------------- | ------------ | :----: | ------------------------------------------------------------------------------------------------------- |
|   1   | Contagem Real  | `web-sqlite` |  250   | Identificar concatenação insegura em consulta SQLite e extrair registros restritos sem alterar o banco. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Consultas e endpoints que filtram ou ocultam registros reais (`is_test`, `deleted_at`, `tenant_id`).
- Inconsistências entre métricas agregadas da UI e contagens do banco de dados.
- Possíveis vazamentos de metadados de auditoria em respostas JSON ou artefatos de apoio.
- Tratamento de parâmetros de filtro, ordenação e paginação.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8091` e artefatos fornecidos no pacote).
2. **Sem força bruta desnecessária:** toda descoberta deve derivar de leitura de respostas, metadados, configurações ou comportamento observável.
3. **Preservação de evidências:** anote o comando exato executado, cabeçalhos relevantes, trechos de resposta e o horário da coleta.
4. **Postura defensiva:** ao concluir cada etapa, traduza o achado em uma correção concreta e testável (como endurecer a configuração sem quebrar o serviço legítimo).

## 5. Metodologia Tática em 4 Fases (Sem Spoilers)

### Fase A: Reconhecimento Silencioso

Confirme que o serviço está acessível, mapeie status HTTP ou banners, identifique o runtime ativo e leia todos os artefatos de apoio disponíveis na pasta da trilha (como `intro.md`, `almanac.md` e `leaks/`, quando presentes).

### Fase B: Modelagem de Confiança

Para cada entrada que o sistema aceita (cabeçalhos, cookies, parâmetros, caminhos, variáveis de ambiente ou arquivos de política), pergunte: **quem controla este dado, onde ele é validado e qual suposição implícita o servidor está fazendo?**

### Fase C: Validação Controlada

Teste uma única hipótese por vez. Compare o comportamento base (requisição legítima) com a variação controlada (valor inesperado, atributo ausente, escopo diferente). Registre qualquer divergência entre o esperado e o observado.

### Fase D: Consolidação e Relatório

Valide o resultado encontrado submetendo a evidência correspondente no formato exigido pela plataforma (`POLYCTF{...}`). Em seguida, documente a causa raiz e a medida corretiva recomendada.

## 6. Checklist de Evidências da Missão

- [ ] Conectividade com o serviço na porta `8091` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
