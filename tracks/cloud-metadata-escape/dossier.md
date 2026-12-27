# Dossiê Operacional: Cloud Metadata: Miragem no Loopback

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `cloud-metadata-escape` | **Modo:** `track` | **Dificuldade:** `hard` | **Runtime:** `container`
> **Porta de Referência:** `8540` | **Foco Técnico:** `backend, network, os` | **SOs Suportados:** `alpine, amazonlinux, flatcar, talos`

## 1. Contexto de Inteligência

Na nuvem efêmera, o endereço de link-local promete apenas respostas inocentes de inventário. Contudo, uma pequena conveniência no cabeçalho de sessão, uma política de bucket relaxada demais e uma API de container exposta em loopback desenham uma escada perigosa. Audite cada degrau em Alpine Linux e feche o caminho antes que o metadado vire credencial.

O ambiente simula serviços típicos de nuvem em um container Alpine: endpoint de metadados de instância, armazenamento de objetos compatível com REST e socket/API de controle local para diagnósticos.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase                   | Categoria             | Pontos | Objetivo Técnico                                              |
| :---: | -------------------------------- | --------------------- | :----: | ------------------------------------------------------------- |
|   1   | Cabecalho de Sessao de Metadados | `access-control`      |  200   | Validar controle de segurança e coletar evidências objetivas. |
|   2   | Politica de Bucket de Objetos    | `storage-acl`         |  200   | Validar controle de segurança e coletar evidências objetivas. |
|   3   | Escopo da API de Container       | `container-isolation` |  250   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Exigência e validação de token/cabeçalho de sessão no serviço de metadados (modelo IMDSv2).
- Permissões de leitura/listagem em políticas de buckets de objetos.
- Escopo e autenticação da API de gerenciamento de containers em loopback.
- Possibilidade de encadeamento entre metadado, credencial temporária e operação privilegiada.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8540` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8540` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
