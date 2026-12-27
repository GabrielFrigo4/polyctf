# Dossiê Operacional: WireGuard Pivot: Túnel e Trânsito Interno

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `network-wireguard-pivot` | **Modo:** `track` | **Dificuldade:** `medium` | **Runtime:** `qemu`
> **Porta de Referência:** `8550` | **Foco Técnico:** `network, os` | **SOs Suportados:** `netbsd, freebsd, openbsd, debian`

## 1. Contexto de Inteligência

Um túnel criptografado não é sinônimo de rede segura quando o mapa de rotas dá acesso ao bairro inteiro. Em um nó NetBSD servindo como ponto de entrada WireGuard, uma vírgula generosa em `AllowedIPs` e uma regra permissiva de trânsito transformam um peer simples em passaporte livre. Audite cada par de chaves, rota e filtro.

Laboratório em NetBSD focado em auditoria de peers WireGuard, escopo de `AllowedIPs`, regras de firewall e roteamento de trânsito para sub-redes internas (porta 8550).

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase                 | Categoria        | Pontos | Objetivo Técnico                                              |
| :---: | ------------------------------ | ---------------- | :----: | ------------------------------------------------------------- |
|   1   | Revisao de AllowedIPs do Peer  | `network-policy` |  150   | Validar controle de segurança e coletar evidências objetivas. |
|   2   | Validacao de Regra de Firewall | `firewall`       |  150   | Validar controle de segurança e coletar evidências objetivas. |
|   3   | Rota Interna da Sub-rede       | `routing`        |  200   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Definições de `AllowedIPs` por peer e sobreposição de prefixos CIDR.
- Regras de encaminhamento entre a interface do túnel (`wg0`) e as interfaces internas.
- Isolamento entre peers diferentes e controle de tráfego lateral.
- Exposição de rotas de gerenciamento ou diagnóstico dentro da VPN.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8550` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8550` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
