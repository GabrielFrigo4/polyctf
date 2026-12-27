# Dossiê Operacional: BadgeForge: Crachá sem Lastro

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `badgeforge` | **Modo:** `challenge` | **Dificuldade:** `easy` | **Runtime:** `incus`
> **Porta de Referência:** `8092` | **Foco Técnico:** `frontend, logic` | **SOs Suportados:** `debian, alpine, freebsd`

## 1. Contexto de Inteligência

O portal interno de emissão de credenciais foi entregue às pressas para o credenciamento do evento anual. Tudo parece polido no navegador: seletor de papel, prévia do crachá, botão de confirmação. Mas basta ouvir o tráfego para desconfiar que o servidor assina embaixo de qualquer afirmação que o cliente envia. Inspecione o fluxo e prove onde a confiança foi terceirizada.

A equipe de eventos pediu um emissor rápido de crachás digitais para visitantes, operadores e administradores. O frontend monta um payload estruturado com o perfil desejado e envia ao backend para registro e emissão.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase    | Categoria   | Pontos | Objetivo Técnico                                                                                              |
| :---: | ----------------- | ----------- | :----: | ------------------------------------------------------------------------------------------------------------- |
|   1   | Emissão de Crachá | `web-logic` |  200   | Identificar parâmetros de perfil confiados ao cliente e validar regras de negócio exclusivamente no servidor. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Formulários e requisições `POST`/`PUT` que transportam atributos de privilégio (`role`, `tier`, `is_admin`).
- Validação exclusiva no cliente via JavaScript, `hidden` inputs ou menus desabilitados.
- Contratos de resposta da API indicando o nível efetivamente emitido pelo servidor.
- Persistência de sessão e reutilização de credenciais recém-geradas.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8092` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8092` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
