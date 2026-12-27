# Almanaque Técnico: BinExp Matrix: Sete Kernels em Chamas

> **Manual de Referência Sem Spoilers**
> **Trilha:** `binexp-matrix` | **Foco:** `binary, os` | **Porta de Referência:** `8401`

## 1. Fundamentos Conceituais

Este Almanaque reúne os conceitos, comandos de diagnóstico e boas práticas de defesa necessários para investigar **BinExp Matrix: Sete Kernels em Chamas** com autonomia, sem entregar respostas prontas ou a localização direta da flag.

Pontos centrais a observar neste domínio:

- Proteções de compilação e linking: PIE, NX/W^X, Stack Canary, RETGUARD e Full RELRO.
- Diferenças entre alocadores de memória (`glibc ptmalloc`, `musl mallocng`, `jemalloc`, `otto malloc`).
- Funções de formatação e checagem de limites em strings e buffers de entrada.
- Mecanismos de sandbox de syscall por SO: `seccomp`, `Capsicum`, `pledge/unveil`, `PaX` e privilégios illumos.

A regra de ouro em qualquer auditoria de sistemas ou aplicações é separar **autenticação** (quem diz ser o chamador), **autorização** (o que o servidor realmente permite), **integridade** (se o dado foi alterado no caminho) e **isolamento** (qual é o raio de impacto caso algo falhe).

## 2. Referência de Comandos Multi-OS

Use os comandos abaixo como ponto de partida para reconhecimento, leitura de estado e coleta de evidências conforme o sistema operacional da sua estação ou alvo.

### Linux

```sh
checksec --file=./alvo 2>/dev/null || readelf -lW ./alvo | head -n 30
readelf -dW ./alvo | grep -E 'BIND_NOW|FLAGS'
```

### FreeBSD / NetBSD / OpenBSD

```sh
readelf -hW ./alvo 2>/dev/null || objdump -p ./alvo | head -n 30
sysctl kern.aslr 2>/dev/null || sysctl security.pax.aslr.enabled 2>/dev/null
```

### OmniOS / illumos

```sh
elfdump -d ./alvo | grep -E 'FLAGS|BIND_NOW'
pldd $$
```

## 3. Heurísticas de Diagnóstico Rápido

1. **Inspecione sempre a resposta completa antes de filtrar:** cabeçalhos HTTP, códigos de status, mensagens de erro e atributos ausentes costumam carregar pistas mais valiosas que apenas o corpo visual.
2. **Compare baseline vs variação:** salve a primeira saída limpa e altere apenas um parâmetro por vez para isolar o efeito real.
3. **Verifique o contexto de execução:** permissões de arquivo, usuário efetivo, diretório atual e variáveis de ambiente explicam grande parte das falhas silenciosas em ambientes Unix.
4. **Confirme se o problema é fail-open ou fail-closed:** quando um cabeçalho, política ou parâmetro falta ou vem malformado, o serviço recusa a ação com segurança ou libera por engano?

## 4. Armadilhas Comuns a Evitar

- Assumir que validações visuais no navegador (campos ocultos, botões desabilitados, rotas fora do menu) impedem chamadas diretas ao servidor.
- Confiar em variáveis de ambiente, cabeçalhos `X-Forwarded-*` ou parâmetros de query sem canonicalização e verificação de origem.
- Testar apenas caminhos felizes e ignorar códigos `400`, `401`, `403`, `405` e `500`, que revelam transições internas de controle.
- Aplicar correções cosméticas (como desligar logs ou modos de proteção) em vez de corrigir a causa raiz.

## 5. Guia de Remediação e Endurecimento

Depois de comprovar tecnicamente o comportamento do laboratório, compare sua análise com estas diretrizes de defesa:

- Compile com `-fstack-protector-strong -fPIE -pie -D_FORTIFY_SOURCE=3 -Wl,-z,relro,-z,now` quando suportado.
- Elimine format strings dinâmicas (`printf(buf)`) e substitua por `printf("%s", buf)`.
- Aplique redução de privilégio e sandbox de syscalls o mais cedo possível após a inicialização.

## 6. Matriz de Diagnóstico por Camada

| Camada              | Pergunta de Verificação                                               | Sinal de Saúde                                                   | Sinal de Risco                                                                 |
| ------------------- | --------------------------------------------------------------------- | ---------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| Interface / Entrada | Todas as entradas passam por validação estrita no servidor?           | Allowlist explícita e rejeição `400`/`403`                       | Confiança em campos ocultos, cabeçalhos livres ou regex permissiva             |
| Identidade e Sessão | A autorização deriva exclusivamente do estado verificado no servidor? | Token opaco ou assinatura forte com `HttpOnly`/`Secure`          | Permissões (`role`, `org_id`, `admin`) lidas direto do cliente                 |
| Sistema Operacional | O processo roda com privilégio mínimo e isolamento nativo?            | Usuário dedicado, sandbox (`seccomp`/`pledge`/`Capsicum`/RBAC)   | Execução como `root`, diretórios graváveis globalmente ou `allow.*` amplo      |
| Rede e Borda        | Apenas as portas e origens necessárias estão alcançáveis?             | Firewall default-deny e separação clara entre público e loopback | Proxies encaminhando cabeçalhos forjados ou rotas `/admin`/`/metrics` expostas |
| Integridade e Logs  | Eventos críticos deixam trilha auditável e consistente?               | Logs em UTC com contexto suficiente para reconstruir ações       | Erros silenciosos, modo `debug` ativo ou metadados sensíveis em resposta       |

## 7. Protocolo de Registro de Evidências

Antes de encerrar a auditoria de `binexp-matrix`, organize suas anotações em quatro blocos curtos e reproduzíveis:

1. **Identificação do alvo:** URL/porta (`8401`), família de SO observada, data/hora em UTC e comando base usado no reconhecimento.
2. **Desvio observado:** requisição ou comando mínimo que demonstra a falha ou lacuna de endurecimento, acompanhado apenas do trecho relevante da resposta.
3. **Impacto operacional:** explique o que um atacante sem privilégio conseguiria ler, alterar ou encadear a partir desse comportamento.
4. **Correção verificável:** descreva a alteração exata de código, política ou configuração e qual teste de regressão confirma que o problema foi eliminado.

## 8. Checklist Pós-Laboratório

- [ ] Sei explicar em duas frases a causa raiz técnica desta trilha.
- [ ] Consigo reproduzir o diagnóstico com um comando mínimo e determinístico.
- [ ] Identifiquei ao menos uma medida preventiva estrutural e uma medida de detecção.
- [ ] Comparei como o mecanismo de proteção muda entre diferentes sistemas operacionais quando aplicável.
- [ ] Registrei impacto e correção verificável sem expor segredos fora do ambiente do laboratório.
