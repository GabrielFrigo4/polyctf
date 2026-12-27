# Dossiê Operacional: Inside Wire: Arena de Privilégio Local

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `lpe-arena` | **Modo:** `track` | **Dificuldade:** `medium` | **Runtime:** `qemu`
> **Porta de Referência:** `8501` | **Foco Técnico:** `os` | **SOs Suportados:** `debian, rocky, alpine, freebsd, openbsd, netbsd, omnios`

## 1. Contexto de Inteligência

Você já está dentro da máquina, mas ainda respira o ar fino de um usuário comum. Em sete sistemas operacionais diferentes, a escada até o topo muda de nome: sudo, doas, RBAC/pfexec, capabilities, cron e binários especiais. Leia cada regra com olhos de auditor e descubra onde a delegação de poder deixou uma fresta aberta.

Trilha comparativa de escalação de privilégio local (LPE) nos sete SOs suportados pelo PolyCTF. O foco é entender mecanismos legítimos de delegação e reconhecer configurações perigosas.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase                         | Categoria   | Pontos | Objetivo Técnico                                              |
| :---: | -------------------------------------- | ----------- | :----: | ------------------------------------------------------------- |
|   1   | Delegacao de Comandos (sudo/doas/RBAC) | `host`      |  100   | Validar controle de segurança e coletar evidências objetivas. |
|   2   | Agendadores & Scripts de Manutencao    | `host`      |  150   | Validar controle de segurança e coletar evidências objetivas. |
|   3   | Binarios com Privilegio Especial       | `host`      |  200   | Validar controle de segurança e coletar evidências objetivas. |
|   4   | Fronteira de Servico Endurecida        | `hardening` |  250   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Políticas de delegação de comandos (`sudoers`, `doas.conf`, `pfexec`/RBAC).
- Agendadores e scripts de manutenção periódica (`cron`, `periodic`, `systemd timers`).
- Binários com privilégio especial (`SUID`, `SGID`, `setcap`, file privileges).
- Permissões de diretórios e `PATH` em rotinas executadas por contas administrativas.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8501` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8501` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
