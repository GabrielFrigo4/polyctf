# Dossiê Operacional: Pledge & Iron: Chroot, Unveil e PF no OpenBSD

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `openbsd-pledge` | **Modo:** `track` | **Dificuldade:** `hard` | **Runtime:** `qemu`
> **Porta de Referência:** `8302` | **Foco Técnico:** `os, backend` | **SOs Suportados:** `openbsd`

## 1. Contexto de Inteligência

No OpenBSD, segurança não é um plug-in instalado na véspera do lançamento: ela nasce no design de cada daemon. `httpd` em chroot, `relayd` na borda, `pledge(2)` e `unveil(2)` cortando chamadas de sistema pela raiz, `doas` enxuto e âncoras `pf` implacáveis. Desafie essa postura hardcore e confirme se nenhuma promessa sobrando enfraqueceu a armadura.

Trilha assinatura do OpenBSD cobrindo `httpd` em chroot (`/var/www`), proxy `relayd`, sandboxing nativo `pledge(2)`/`unveil(2)`, delegação `doas` e filtragem com `pf`.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase                   | Categoria   | Pontos | Objetivo Técnico                                              |
| :---: | -------------------------------- | ----------- | :----: | ------------------------------------------------------------- |
|   1   | httpd em chroot & relayd         | `web`       |  150   | Validar controle de segurança e coletar evidências objetivas. |
|   2   | Superficie pledge(2) & unveil(2) | `sandbox`   |  200   | Validar controle de segurança e coletar evidências objetivas. |
|   3   | Politica doas & Ancoras pf       | `host`      |  250   | Validar controle de segurança e coletar evidências objetivas. |
|   4   | Postura Hardcore Consolidada     | `hardening` |  250   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Escopo de arquivos expostos dentro do chroot `/var/www` e regras de `httpd.conf`.
- Cabeçalhos e encaminhamento em `relayd.conf`.
- Promises de `pledge(2)` e caminhos liberados em `unveil(2)` nos serviços.
- Política `/etc/doas.conf` e âncoras/regras de `/etc/pf.conf`.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8302` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8302` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
