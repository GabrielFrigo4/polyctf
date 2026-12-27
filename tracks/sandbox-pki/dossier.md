# Dossiê Operacional: Trust Vault: PKI, mTLS e Containers Efêmeros

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `sandbox-pki` | **Modo:** `track` | **Dificuldade:** `medium` | **Runtime:** `qemu`
> **Porta de Referência:** `8401` | **Foco Técnico:** `os, backend` | **SOs Suportados:** `debian, rocky, alpine, freebsd, openbsd, netbsd, omnios`

## 1. Contexto de Inteligência

Criptografia forte só protege até o primeiro certificado vencido ou raiz confiada por conveniência. Nesta trilha multi-SO, você audita trust stores, valida handshakes mTLS, inspeciona cadeias de emissão e revisa containers efêmeros que sobem e somem sem deixar rastro. Prove que a confiança está ancorada em matemática e política, não em hábito.

Trilha multi-SO (porta 8401) focada em infraestrutura de chaves públicas (PKI), trust stores do sistema, autenticação mútua TLS (mTLS), rotação de certificados e política de cifras em containers efêmeros.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase                      | Categoria   | Pontos | Objetivo Técnico                                              |
| :---: | ----------------------------------- | ----------- | :----: | ------------------------------------------------------------- |
|   1   | Trust Stores & Certificados Locais  | `pki`       |  100   | Validar controle de segurança e coletar evidências objetivas. |
|   2   | Isolamento com Containers Efemeros  | `sandbox`   |  150   | Validar controle de segurança e coletar evidências objetivas. |
|   3   | Servico mTLS & Validacao de Cliente | `pki`       |  200   | Validar controle de segurança e coletar evidências objetivas. |
|   4   | Rotacao & Politica de Cifras        | `hardening` |  250   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Cadeias de certificados X.509, SANs, datas de validade e `KeyUsage`/`ExtendedKeyUsage`.
- Trust stores locais por família de SO e âncoras extras adicionadas manualmente.
- Exigência de certificado cliente em handshakes mTLS e validação de emissor.
- Versões de protocolo TLS aceitas e política de cifras fortes.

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
