# Dossiê Operacional: ProxyRelay: Allowlist Canônica de Upstream

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `proxyrelay` | **Modo:** `challenge` | **Dificuldade:** `medium` | **Runtime:** `incus`
> **Porta de Referência:** `8097` | **Foco Técnico:** `backend, logic, network` | **SOs Suportados:** `debian, alpine, freebsd`

## 1. Contexto de Inteligência

Um encaminhador de webhooks nasceu para conectar parceiros externos sem expor a rede interna. A regra parecia cristalina: apenas destinos permitidos passam pela catraca. Mas URLs adoram disfarces, redirecionamentos e resoluções inesperadas em loopback. Teste os limites da canonicalização antes que o relay entregue pacotes para a própria sala de máquinas.

O serviço ProxyRelay (porta 8097) recebe URLs de webhook/upstream e aplica validação em loopback antes de encaminhar a requisição HTTP.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase | Categoria     | Pontos | Objetivo Técnico                                              |
| :---: | -------------- | ------------- | :----: | ------------------------------------------------------------- |
|   1   | Nível 1        | `api-routing` |  325   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Parsing e normalização de URL (esquema, credenciais embutidas `@`, porta, codificação percentual).
- Resolução DNS/IP para endereços privados, loopback (`127.0.0.0/8`, `::1`) e link-local.
- Comportamento diante de redirecionamentos HTTP (`301`/`302`/`307`).
- Revalidação de destino após resolução efetiva do endereço IP.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8097` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8097` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
