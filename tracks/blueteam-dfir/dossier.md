# Dossiê Operacional: Silent Trace: Crônica do Incidente

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `blueteam-dfir` | **Modo:** `track` | **Dificuldade:** `medium` | **Runtime:** `qemu`
> **Porta de Referência:** `8201` | **Foco Técnico:** `os` | **SOs Suportados:** `debian, rocky, alpine, freebsd, openbsd, netbsd, omnios`

## 1. Contexto de Inteligência

As luzes do painel não piscaram quando o invasor entrou, mas os discos raramente esquecem. Em sete famílias de sistemas operacionais, cada daemon deixou fragmentos espalhados entre journald, auditd, syslog, pflog e manifestos SMF. Reconstrua a linha do tempo, separe o ruído do sinal e entregue um laudo forense digno de resposta a incidentes.

Após uma suspeita de acesso indevido em ambiente heterogêneo, a equipe de resposta preservou logs de autenticação, registros de daemons, pacotes de firewall e metadados de serviços para investigação cruzada.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase                      | Categoria   | Pontos | Objetivo Técnico                                              |
| :---: | ----------------------------------- | ----------- | :----: | ------------------------------------------------------------- |
|   1   | Triagem de Autenticacao & Timeline  | `dfir`      |  100   | Validar controle de segurança e coletar evidências objetivas. |
|   2   | Deteccao de Persistencia em Daemons | `dfir`      |  150   | Validar controle de segurança e coletar evidências objetivas. |
|   3   | Correlacao de Rede & Firewall       | `dfir`      |  200   | Validar controle de segurança e coletar evidências objetivas. |
|   4   | Relatorio de Contencao & Licoes     | `hardening` |  250   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Logs de autenticação e elevação (`journalctl`, `/var/log/auth.log`, `/var/log/secure`, `/var/log/messages`).
- Trilhas de auditoria de kernel (`auditd`, `ausearch`, `pflog`).
- Persistência em agendadores e serviços (`systemd`, `cron`, `rc.d`, `SMF`).
- Correlação temporal (UTC vs horário local) entre múltiplos hosts.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8201` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8201` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
