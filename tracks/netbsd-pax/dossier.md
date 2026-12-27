# Dossiê Operacional: Portable Shield: PaX e Veriexec no NetBSD

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `netbsd-pax` | **Modo:** `track` | **Dificuldade:** `hard` | **Runtime:** `qemu`
> **Porta de Referência:** `8303` | **Foco Técnico:** `os, binary` | **SOs Suportados:** `netbsd`

## 1. Contexto de Inteligência

Silencioso, portátil e obsessivo com engenharia limpa, o NetBSD guarda defesas que muitos ambientes modernos só imitaram anos depois. PaX MPROTECT, ASLR, Segvguard, Veriexec e npf trabalham em conjunto como relojoaria suíça. Inspecione cada mola dessa proteção e veja como a integridade do kernel se sustenta.

Trilha assinatura do NetBSD explorando controles nativos de proteção de memória (PaX MPROTECT, ASLR, Segvguard), verificação de integridade de executáveis (Veriexec), firewall `npf` e conceitos de rump kernel.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase                            | Categoria | Pontos | Objetivo Técnico                                              |
| :---: | ----------------------------------------- | --------- | :----: | ------------------------------------------------------------- |
|   1   | Controles PaX (MPROTECT, ASLR, Segvguard) | `binary`  |  150   | Validar controle de segurança e coletar evidências objetivas. |
|   2   | Integridade com Veriexec                  | `host`    |  200   | Validar controle de segurança e coletar evidências objetivas. |
|   3   | Filtragem com npf & Arquitetura rump      | `network` |  250   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Estado global e flags por binário (`paxctl`) para PaX MPROTECT, ASLR e Segvguard.
- Assinaturas e políticas de acesso do Veriexec (`/etc/signatures`).
- Regras stateful e NAT do firewall `npf` (`/etc/npf.conf`).
- Separação de privilégios e superfícies reduzidas inspiradas em rump kernels.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8303` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8303` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
