# Dossiê Operacional: Windows AD Lite: Trilha SMB, SPN e ACL

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `windows-ad-lite` | **Modo:** `track` | **Dificuldade:** `easy` | **Runtime:** `vm`
> **Porta de Referência:** `8560` | **Foco Técnico:** `os, backend` | **SOs Suportados:** `windows`

## 1. Contexto de Inteligência

No ambiente corporativo Windows, raramente é um exploit cinematográfico que abre a porta: quase sempre é um compartilhamento SMB esquecido, um SPN mal documentado ou uma tarefa agendada com ACL generosa demais. Munido de PowerShell e método, mapeie os vínculos entre serviços e permissões para encerrar a escalada antes que ela comece.

Auditoria defensiva de ambiente Windows (porta 8560) cobrindo compartilhamentos SMB, inventário de Service Principal Names (SPNs) e ACLs de tarefas agendadas via PowerShell.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase                  | Categoria        | Pontos | Objetivo Técnico                                              |
| :---: | ------------------------------- | ---------------- | :----: | ------------------------------------------------------------- |
|   1   | Revisao de Compartilhamento SMB | `smb-audit`      |  100   | Validar controle de segurança e coletar evidências objetivas. |
|   2   | Inventario de SPN de Servico    | `identity-audit` |  150   | Validar controle de segurança e coletar evidências objetivas. |
|   3   | ACL de Tarefa Agendada          | `acl-audit`      |  150   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Permissões de compartilhamento e NTFS em shares SMB (`Get-SmbShare`, `Get-SmbShareAccess`).
- Contas de serviço com SPNs registrados e risco de exposição de credenciais.
- ACLs de tarefas agendadas e binários/scripts acionados por contas privilegiadas.
- Logs operacionais e políticas de menor privilégio.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8560` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8560` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
