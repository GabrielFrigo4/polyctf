# Dossiê Operacional: BinExp Matrix: Sete Kernels em Chamas

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `binexp-matrix` | **Modo:** `track` | **Dificuldade:** `hard` | **Runtime:** `qemu`
> **Porta de Referência:** `8401` | **Foco Técnico:** `binary, os` | **SOs Suportados:** `debian, rocky, alpine, freebsd, openbsd, netbsd, omnios`

## 1. Contexto de Inteligência

O mesmo código em C11 compilado em sete sistemas operacionais distintos não gera sete destinos iguais. Entre canários de pilha, RETGUARD, ASLR agressivo, alocadores endurecidos e sandboxes de syscall, cada kernel conta uma história própria de defesa em profundidade. Mapeie a matriz comparativa e entenda o que realmente segura a linha quando a memória sangra.

Um laboratório de engenharia de confiabilidade mantém a mesma família de binários C11 em Debian, Rocky, Alpine, FreeBSD, OpenBSD, NetBSD e OmniOS. Cada plataforma ativa mitigações distintas no compilador, linker e kernel.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase                            | Categoria | Pontos | Objetivo Técnico                                              |
| :---: | ----------------------------------------- | --------- | :----: | ------------------------------------------------------------- |
|   1   | B1: Pilha, Canary & RETGUARD              | `binary`  |  150   | Validar controle de segurança e coletar evidências objetivas. |
|   2   | B2: Ciclo de Vida de Heap & Alocadores    | `binary`  |  200   | Validar controle de segurança e coletar evidências objetivas. |
|   3   | B3: Format Strings & Validacao de Limites | `binary`  |  200   | Validar controle de segurança e coletar evidências objetivas. |
|   4   | B4: Sandboxing de Syscalls Cross-OS       | `sandbox` |  250   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Proteções de compilação e linking: PIE, NX/W^X, Stack Canary, RETGUARD e Full RELRO.
- Diferenças entre alocadores de memória (`glibc ptmalloc`, `musl mallocng`, `jemalloc`, `otto malloc`).
- Funções de formatação e checagem de limites em strings e buffers de entrada.
- Mecanismos de sandbox de syscall por SO: `seccomp`, `Capsicum`, `pledge/unveil`, `PaX` e privilégios illumos.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8401` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8401` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
