# Dossiê Operacional: KernelLock: Mitigações e ABI Binária

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `kernellock` | **Modo:** `challenge` | **Dificuldade:** `hard` | **Runtime:** `incus`
> **Porta de Referência:** `8095` | **Foco Técnico:** `os, binary` | **SOs Suportados:** `debian, alpine, freebsd`

## 1. Contexto de Inteligência

Um serviço de conformidade binária promete certificar se cada executável cumpre as travas mínimas de memória e isolamento antes da homologação. Mas comparar ASLR, RELRO, W^X e sandboxes entre sete sistemas operacionais exige precisão cirúrgica: um único flag ignorado abre uma exceção silenciosa. Audite o avaliador e desmonte as suposições frágeis.

O KernelLock avalia perfis de segurança binária e conformidade ABI em um serviço local (porta 8095), comparando proteções de memória e mecanismos de sandbox disponíveis por sistema operacional.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase              | Categoria          | Pontos | Objetivo Técnico                                                                                                                       |
| :---: | --------------------------- | ------------------ | :----: | -------------------------------------------------------------------------------------------------------------------------------------- |
|   1   | Perfil de Hardening Binário | `binary-hardening` |  450   | Correlacionar proteções de compilação (PIE, RELRO completo, NX/W^X) com sandboxing do sistema operacional (seccomp, Capsicum, pledge). |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Políticas de conformidade para ASLR, PIE, NX/W^X, Stack Canary e Full RELRO.
- Divergências de nomenclatura e semântica de proteção entre Linux e BSD/illumos.
- Tratamento de campos ausentes ou valores ambíguos na validação do serviço.
- Regras de rejeição fail-closed versus permissões implícitas fail-open.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8095` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8095` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
