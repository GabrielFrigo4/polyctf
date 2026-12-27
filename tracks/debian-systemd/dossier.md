# Dossiê Operacional: Debian Systemd: Muralha de Unidades

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `debian-systemd` | **Modo:** `track` | **Dificuldade:** `medium` | **Runtime:** `qemu`
> **Porta de Referência:** `8306` | **Foco Técnico:** `os` | **SOs Suportados:** `debian`

## 1. Contexto de Inteligência

No coração de um servidor Debian clássico, systemd e AppArmor oferecem um arsenal inteiro de contenção que poucos administradores ligam até o primeiro susto. Unidades soltas, perfis em modo apenas de observação e capabilities sobrando criam uma falsa sensação de ordem. Endureça cada fronteira e meça o que sobra da superfície.

A trilha assinatura de Debian analisa três pilares nativos de contenção em Linux moderno: diretivas de sandboxing do systemd, perfis MAC do AppArmor e redução granular de Linux capabilities.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase                         | Categoria   | Pontos | Objetivo Técnico                                              |
| :---: | -------------------------------------- | ----------- | :----: | ------------------------------------------------------------- |
|   1   | Hardening de Unidades systemd          | `host`      |  150   | Validar controle de segurança e coletar evidências objetivas. |
|   2   | Perfis AppArmor (Complain vs Enforce)  | `isolation` |  200   | Validar controle de segurança e coletar evidências objetivas. |
|   3   | Linux Capabilities & Superficie Minima | `hardening` |  250   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Pontuação de exposição de serviços via `systemd-analyze security`.
- Perfis AppArmor em modo `complain` versus `enforce` e logs de negação.
- Capabilities concedidas ao processo (`CapEff`, `CapPrm`, `CapBnd`, `AmbientCapabilities`).
- Acesso desnecessário a `/home`, `/root`, `/tmp` compartilhado e namespaces de rede.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8306` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8306` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
