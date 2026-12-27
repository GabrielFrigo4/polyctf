# Dossiê Operacional: ElfAudit: Perfil de Hardening ELF & Seccomp

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `elfaudit` | **Modo:** `challenge` | **Dificuldade:** `hard` | **Runtime:** `incus`
> **Porta de Referência:** `8098` | **Foco Técnico:** `binary, os` | **SOs Suportados:** `debian, alpine, freebsd`

## 1. Contexto de Inteligência

Antes de um binário nativo pisar em produção, o portão de release cobra a conta sem negociar. Cada flag ausente no cabeçalho ELF ou filtro seccomp frouxo demais pode virar o detalhe que transforma um bug comum em comprometimento remoto. Passe o pente-fino nos metadados de memória e prove que a compilação cumpre o contrato de segurança.

O serviço ElfAudit atua como release-gate automatizado para binários ELF em container Debian (porta 8098), verificando mitigações clássicas de memória (PIE, NX, Stack Canary, Full RELRO) e política seccomp.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase | Categoria      | Pontos | Objetivo Técnico                                              |
| :---: | -------------- | -------------- | :----: | ------------------------------------------------------------- |
|   1   | Nível 1        | `binary-audit` |  475   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Cabeçalhos de programa (`PT_GNU_STACK`, `PT_GNU_RELRO`, `PT_DYNAMIC`) e tipo ELF (`ET_DYN` vs `ET_EXEC`).
- Símbolos de proteção de pilha (`__stack_chk_fail`) e vinculação imediata (`BIND_NOW`).
- Contrato de verificação e schema exigido pelo release-gate HTTP.
- Cobertura de filtros seccomp/BPF para syscalls críticas.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8098` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8098` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
