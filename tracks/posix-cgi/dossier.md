# Dossiê Operacional: POSIX CGI: Fronteira de Parsing no OpenBSD

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `posix-cgi` | **Modo:** `track` | **Dificuldade:** `medium` | **Runtime:** `qemu`
> **Porta de Referência:** `8530` | **Foco Técnico:** `backend, binary, os` | **SOs Suportados:** `openbsd, freebsd, netbsd, alpine`

## 1. Contexto de Inteligência

Direto dos clássicos que sobrevivem ao tempo, uma interface CGI escrita em C11 e POSIX `sh` roda enxuta sobre OpenBSD. Sem frameworks pesados para esconder erros, cada byte de query string e cada aspas no shell ganham importância absoluta. Examine o parsing de entrada, separe configuração de execução e descubra onde a simplicidade foi testada além do limite.

Auditoria defensiva em OpenBSD combinando CGI em C11 e scripts POSIX `sh` na porta 8530. O foco está em parsing seguro de `QUERY_STRING`, sanitização de ambiente e isolamento de configuração estática.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase                     | Categoria          | Pontos | Objetivo Técnico                                              |
| :---: | ---------------------------------- | ------------------ | :----: | ------------------------------------------------------------- |
|   1   | Parsing de Query String CGI        | `input-validation` |  150   | Validar controle de segurança e coletar evidências objetivas. |
|   2   | Separacao de Configuracao Estatica | `info-exposure`    |  200   | Validar controle de segurança e coletar evidências objetivas. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Parsing e decodificação URL de `QUERY_STRING` e cabeçalhos `HTTP_*`.
- Passagem de parâmetros entre C11 e scripts POSIX `sh` (risco de quebra de contexto).
- Localização e permissões de arquivos de configuração estática.
- Escopo de execução dentro de chroot e sandboxes do OpenBSD.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8530` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8530` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
