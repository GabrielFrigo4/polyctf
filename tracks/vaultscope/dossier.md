# Dossiê Operacional: VaultScope: Isolamento Multi-Tenant

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `vaultscope` | **Modo:** `challenge` | **Dificuldade:** `medium` | **Runtime:** `incus`
> **Porta de Referência:** `8093` | **Foco Técnico:** `backend, logic` | **SOs Suportados:** `debian, alpine, freebsd`

## 1. Contexto de Inteligência

Em um cofre de relatórios corporativos compartilhado por várias empresas, uma única parede invisível separa dados de clientes diferentes. O cabeçalho de organização chega educadamente na requisição, mas o servidor esqueceu de perguntar se ele realmente pertence ao dono da sessão. Teste a fronteira multi-tenant e documente o risco antes do vazamento real.

API corporativa multi-tenant (porta 8093) onde relatórios são segmentados por identificador de organização transmitido em cabeçalho HTTP junto da sessão autenticada.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase           | Categoria   | Pontos | Objetivo Técnico                                                                                           |
| :---: | ------------------------ | ----------- | :----: | ---------------------------------------------------------------------------------------------------------- |
|   1   | Fronteira de Organização | `api-authz` |  300   | Verificar falhas de autorização em nível de objeto (BOLA/IDOR) e vincular consultas ao tenant autenticado. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Cabeçalhos de escopo organizacional (`X-Org-Id`, `X-Tenant-Id`) versus identidade da sessão.
- Endpoints de listagem e detalhe de relatórios (IDOR / BOLA cross-tenant).
- Comparação de respostas ao variar identificadores de tenant.
- Ausência de validação cruzada entre `session.org_id` e recurso solicitado.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8093` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8093` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
