# Dossiê Operacional: Sandbox Express: Sinal de Bancada

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `sandbox-express` | **Modo:** `challenge` | **Dificuldade:** `sandbox` | **Runtime:** `any`
> **Porta de Referência:** `8099` | **Foco Técnico:** `frontend` | **SOs Suportados:** `debian, alpine, freebsd, openbsd`

## 1. Contexto de Inteligência

Antes de entrar em campo aberto, todo operador testa os instrumentos na bancada. Um serviço HTTP enxuto foi deixado online com um único sinal de diagnóstico para validar sua leitura de cabeçalhos, o ritmo da interface e a submissão de flags. Nenhum labirinto, nenhuma armadilha: apenas o primeiro pulso da operação.

Ambiente introdutório de uma única flag (porta 8099) criado para calibrar ferramentas HTTP, entender o ciclo briefing -> investigação -> submissão e confirmar que a bancada local responde.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase   | Categoria | Pontos | Objetivo Técnico                                                    |
| :---: | ---------------- | --------- | :----: | ------------------------------------------------------------------- |
|   1   | Sinal de Bancada | `recon`   |   50   | Validar ponta a ponta o fluxo de um Desafio (challenge) no PolyCTF. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Endpoint de verificação de saúde (`/health`) e cabeçalhos HTTP de resposta.
- Inspeção completa de status code, headers e corpo JSON/texto.
- Fluxo de submissão de flag no formato `POLYCTF{...}` na interface web.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8099` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8099` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
