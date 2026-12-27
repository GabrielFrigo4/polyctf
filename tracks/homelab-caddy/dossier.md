# Dossiê Operacional: HomeLab Caddy: Fronteira do Proxy Reverso

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `homelab-caddy` | **Modo:** `track` | **Dificuldade:** `easy` | **Runtime:** `container`
> **Porta de Referência:** `8520` | **Foco Técnico:** `frontend, backend, network` | **SOs Suportados:** `devuan, debian, alpine, artix`

## 1. Contexto de Inteligência

Todo bom laboratório doméstico começa simples: um servidor Devuan, um Caddy elegante cuidando do proxy reverso e um backend Node.js respondendo lá atrás. Até o dia em que cabeçalhos de encaminhamento e rotas de métricas ficam visíveis para quem não deveria. Trace o caminho de cada requisição entre a borda e o aplicativo e feche os desvios.

Cenário clássico de homelab em Devuan (init clássico sem systemd): Caddy atua como proxy reverso diante de uma API Node.js local na porta 8520, com endpoints operacionais e cabeçalhos `X-Forwarded-*`.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase                 | Categoria        | Pontos | Objetivo Técnico                                              |
| :---: | ------------------------------ | ---------------- | :----: | ------------------------------------------------------------- |
|   1   | Cabecalhos de Proxy Confiavel  | `access-control` |  100   | Validar controle de segurança e coletar evidências objetivas. |
|   2   | Isolamento de Metricas e Admin | `info-exposure`  |  150   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Cabeçalhos de encaminhamento (`X-Forwarded-For`, `X-Forwarded-Proto`, `X-Real-IP`, `Host`).
- Roteamento e exposição acidental de rotas administrativas ou `/metrics`.
- Confiança cega do backend Node.js em cabeçalhos definidos pelo cliente.
- Configuração do bloco `Caddyfile` e sanitização de prefixos de caminho.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8520` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8520` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
