# Dossiê Operacional: Jailhouse ZFS: Fortaleza Capsicum

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `freebsd-jailhouse` | **Modo:** `track` | **Dificuldade:** `hard` | **Runtime:** `qemu`
> **Porta de Referência:** `8301` | **Foco Técnico:** `os` | **SOs Suportados:** `freebsd`

## 1. Contexto de Inteligência

Construir uma FreeBSD Jail artesanal é uma arte de precisão: cada parâmetro `allow.*` define o tamanho exato da jaula, enquanto ZFS delega snapshots e Capsicum retira privilégios no instante em que o processo começa a trabalhar. Quando uma peça é colocada fora de esquadro, o isolamento vira cenário. Audite a prisão completa de ponta a ponta.

Trilha assinatura de FreeBSD cobrindo Jails sem abstrações pesadas, delegação de datasets ZFS, modo de capacidade Capsicum (`cap_enter`) e endurecimento com `pf`/`ipfw` e `rc.d`.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase                      | Categoria   | Pontos | Objetivo Técnico                                              |
| :---: | ----------------------------------- | ----------- | :----: | ------------------------------------------------------------- |
|   1   | Jail Artesanal & Parametros allow.* | `isolation` |  150   | Validar controle de segurança e coletar evidências objetivas. |
|   2   | Delegacao ZFS & Snapshots           | `host`      |  200   | Validar controle de segurança e coletar evidências objetivas. |
|   3   | Capsicum Capability Mode            | `sandbox`   |  250   | Validar controle de segurança e coletar evidências objetivas. |
|   4   | pf/ipfw & rc.d Endurecido           | `hardening` |  250   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Parâmetros `allow.*` em `/etc/jail.conf` (ex: `allow.raw_sockets`, `allow.mount`, `allow.chflags`).
- Delegação de propriedades e snapshots ZFS (`zfs allow`, `jailed=on`).
- Fronteiras de syscalls em processos que adotam Capsicum.
- Regras de filtragem e egress control no `pf`/`ipfw`.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8301` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8301` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
