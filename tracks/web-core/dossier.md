# Dossiê Operacional: Glass Console: Fundamentos Web e Controle de Acesso

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `web-core` | **Modo:** `track` | **Dificuldade:** `easy` | **Runtime:** `incus`
> **Porta de Referência:** `8101` | **Foco Técnico:** `frontend, backend, logic` | **SOs Suportados:** `debian, rocky, alpine, freebsd, devuan, omnios`

## 1. Contexto de Inteligência

Uma console de vidro translúcido permite enxergar claramente como aplicações web reais quebram: primeiro um cabeçalho de autenticação mal conferido, depois um identificador de registro sem escopo, até o mini-portal integrado onde cada detalhe de autorização se conecta. Perfeita para forjar reflexos sólidos em containers de sistema sem depender de truques de kernel.

Trilha modular independente de kernel (porta 8101) executável em containers de sistema (Incus, Jails e Zones), cobrindo recon, cabeçalhos de auth, IDOR/BOLA e hardening operacional.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase                      | Categoria   | Pontos | Objetivo Técnico                                              |
| :---: | ----------------------------------- | ----------- | :----: | ------------------------------------------------------------- |
|   1   | Micro-lab 1A: Recon & Auth Header   | `web`       |  100   | Validar controle de segurança e coletar evidências objetivas. |
|   2   | Micro-lab 1B: IDOR & Record Scoping | `web`       |  150   | Validar controle de segurança e coletar evidências objetivas. |
|   3   | Desafio Integrado: Mini-Portal      | `web`       |  200   | Validar controle de segurança e coletar evidências objetivas. |
|   4   | Travas Operacionais & Hardening     | `hardening` |  250   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Reconhecimento de rotas, métodos HTTP e cabeçalhos de autenticação.
- Controle de acesso horizontal e vertical (IDOR e escopo de registros).
- Fluxo completo de sessão em mini-portal integrado.
- Travas operacionais e validação consistente no backend.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8101` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8101` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
