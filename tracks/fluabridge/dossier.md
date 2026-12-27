# Dossiê Operacional: FluaBridge: Ponte Lua em FreeBSD Jail

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `fluabridge` | **Modo:** `track` | **Dificuldade:** `medium` | **Runtime:** `jail`
> **Porta de Referência:** `8510` | **Foco Técnico:** `backend, os` | **SOs Suportados:** `freebsd`

## 1. Contexto de Inteligência

No coração de uma FreeBSD Jail silenciosa, uma ponte leve em Lua/flua liga configuração do sistema a comandos operacionais. Tudo parece estável até o momento em que variáveis de ambiente não filtradas ou caminhos relativos atravessam a fronteira pretendida. Investigue a ponte, valide a resolução de rotas e preserve a honra da Jail.

A arquitetura emprega `flua` (interpretador Lua nativo do FreeBSD) dentro de uma Jail dedicada, expondo serviço local na porta 8510 para ler parâmetros e despachar configurações.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase                      | Categoria         | Pontos | Objetivo Técnico                                              |
| :---: | ----------------------------------- | ----------------- | :----: | ------------------------------------------------------------- |
|   1   | Ambiente de Configuracao da Ponte   | `isolation`       |  150   | Validar controle de segurança e coletar evidências objetivas. |
|   2   | Canonicalizacao de Caminhos da Jail | `path-validation` |  200   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Variáveis de ambiente herdadas ou injetadas na inicialização da ponte Lua.
- Canonicalização de caminhos (`..`, symlinks, prefixos parciais) dentro da Jail.
- Separação entre código de configuração e dados de entrada externos.
- Fronteiras efetivas de isolamento do ambiente FreeBSD Jail.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8510` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8510` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
