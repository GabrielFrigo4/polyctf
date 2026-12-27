# Dossiê Operacional: Padaria do Zé: Cardápio QR

> **Classificação:** Briefing Pré-Missão (sem spoilers de flag)
> **Identificador:** `padaria-qr` | **Modo:** `challenge` | **Dificuldade:** `tutorial` | **Runtime:** `any`
> **Porta de Referência:** `8100` | **Foco Técnico:** `frontend, backend, logic` | **SOs Suportados:** `alpine, debian, rocky, freebsd`

## 1. Contexto de Inteligência

Na esquina mais movimentada do bairro, o Zé colocou no ar um cardápio por QR Code gerado em uma tarde com IA e publicado direto em PaaS. O pão de queijo sai quente, mas a política de acesso por linha (RLS) ficou escancarada para a chave pública que mora no navegador de cada cliente. Siga as pistas e prove por que a vitrine nunca deve guardar a chave do cofre.

Desafio tutorial guiado em aplicação de cardápio QR servida em modelo PaaS/BaaS (porta 8100). A configuração estática pública (`/config.js`) expõe parâmetros que o navegador usa contra `/rest/v1/*`.

Seu papel como operador não é disparar testes cegos até algo responder por sorte. A missão exige leitura cuidadosa da arquitetura, formulação de hipóteses verificáveis e comprovação objetiva de cada falha ou propriedade de endurecimento encontrada.

## 2. Mapa de Objetivos e Níveis

| Nível | Título da Fase             | Categoria        | Pontos | Objetivo Técnico                                                                                                              |
| :---: | -------------------------- | ---------------- | :----: | ----------------------------------------------------------------------------------------------------------------------------- |
|   1   | Chave Pública e RLS Aberta | `access-control` |  100   | Identificar falhas reais de controle de acesso (Broken Access Control / RLS ausente) em apps PaaS gerados por IA sem revisão. |

## 3. Superfície de Ataque e Auditoria

Os seguintes vetores merecem inspeção prioritária durante a operação:

- Bundles públicos e arquivos de configuração estáticos (`/config.js`, `/env.js`).
- Endpoints REST no estilo BaaS (`/rest/v1/*`) e cabeçalhos `X-Api-Key` / `Authorization`.
- Diferença entre dados públicos de cardápio e tabelas sensíveis (`orders`, `users`, `audit_logs`).
- Ausência ou permissividade excessiva de Row-Level Security (RLS) no backend.

## 4. Regras de Engajamento e Higiene Operacional

1. **Escopo estrito:** concentre sua coleta no alvo local da trilha (porta `8100` e artefatos fornecidos no pacote).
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

- [ ] Conectividade com o serviço na porta `8100` confirmada.
- [ ] Contexto operacional e `almanac.md` revisados antes dos testes ativos.
- [ ] Superfícies de entrada e fronteiras de confiança mapeadas.
- [ ] Pelo menos uma hipótese validada de forma reproduzível e mínima.
- [ ] Flag(s) submetida(s) sem compartilhamento indevido de dados sensíveis.
- [ ] Recomendações de hardening anotadas para referência futura.
