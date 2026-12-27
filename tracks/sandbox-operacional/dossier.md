# Dossiê Operacional: Sandbox Operacional: Primeiro Contato

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `sandbox-operacional` | **Modo:** `track` | **Dificuldade:** `sandbox` | **Runtime:** `any`
> **Porta de Referência:** `8091` | **Foco Técnico:** `frontend, os` | **SOs Suportados:** `debian, alpine, freebsd, openbsd`

## 1. Contexto de Inteligência

Esta é a sua sala de aclimatação no PolyCTF: sem relógio correndo, sem kernel hostil, apenas a coreografia essencial entre dossiê, artefatos vazados, Almanaque técnico e submissão de flags. Explore cada painel com calma, valide sua rotina de coleta de evidências e saia pronto para as missões reais.

Trilha introdutória em dois níveis (porta 8091) desenhada para apresentar o fluxo de trabalho do PolyCTF: leitura do `intro.md`, `dossier.md`, consulta ao `almanac.md` e registro de flags.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase                  | Categoria | Pontos | Objetivo Técnico                                                      |
| :---: | ------------------------------- | --------- | :----: | --------------------------------------------------------------------- |
|   1   | Reconhecimento de Superfície    | `recon`   |   50   | Entender o ciclo briefing -> reconhecimento -> submissão de flag.     |
|   2   | Leitura de Artefato e Almanaque | `os`      |   75   | Usar o Almanaque integrado como referência rápida durante a operação. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Reconhecimento básico da superfície HTTP local e resposta de endpoints documentados.
- Correlação entre artefatos de apoio/leaks e o contexto descrito no dossiê.
- Leitura de cabeçalhos e estruturas simples de resposta.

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
