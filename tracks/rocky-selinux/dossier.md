# Dossiê Operacional: Rocky SELinux: Jaula Rotulada em Enforcing

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `rocky-selinux` | **Modo:** `track` | **Dificuldade:** `medium` | **Runtime:** `qemu`
> **Porta de Referência:** `8305` | **Foco Técnico:** `os` | **SOs Suportados:** `rocky`

## 1. Contexto de Inteligência

No universo corporativo RPM, o primeiro instinto diante de um erro de permissão costuma ser desligar o SELinux e torcer pelo melhor. Aqui, fazemos o oposto: mergulhamos em contextos de tipo, logs AVC, zonas do `firewalld` e containers Podman rootless até a jaula encaixar sem atrito. Descubra onde o rótulo protege e onde a exceção sobra.

Trilha assinatura do Rocky Linux cobrindo SELinux em modo `Enforcing`, interpretação de auditoria AVC, segmentação com `firewalld` (zonas e rich rules) e isolamento de containers Podman rootless.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase                    | Categoria   | Pontos | Objetivo Técnico                                              |
| :---: | --------------------------------- | ----------- | :----: | ------------------------------------------------------------- |
|   1   | Contextos SELinux & Auditoria AVC | `isolation` |  150   | Validar controle de segurança e coletar evidências objetivas. |
|   2   | Zonas & Rich Rules no firewalld   | `network`   |  200   | Validar controle de segurança e coletar evidências objetivas. |
|   3   | Podman Rootless & User Namespaces | `sandbox`   |  250   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Modo atual do SELinux (`Enforcing`, `Permissive`, `Disabled`) e rótulos de arquivos/processos (`ls -Z`, `ps -Z`).
- Negações AVC registradas em `/var/log/audit/audit.log` e booleans ativos.
- Regras ativas de zonas, serviços e rich rules no `firewalld`.
- Namespaces de usuário e opções `:Z`/`:z` em volumes Podman rootless.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8305` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8305` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
