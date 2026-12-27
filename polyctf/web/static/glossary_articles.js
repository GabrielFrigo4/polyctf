(() => {
	"use strict";

	const CATEGORY_GUIDES = {
		Infraestrutura: {
			how: "Camada responsável por executar convidados com isolamento de hardware ou compartilhamento controlado de núcleo.",
			labUse: "Use VM quando o sistema convidado exigir núcleo diferente do hospedeiro; prefira container quando o núcleo coincidir e você quiser subida rápida.",
			risk: "Superfícies críticas incluem dispositivos emulados, volumes montados do host e sockets administrativos expostos sem restrição.",
		},
		Laboratório: {
			how: "Componente operacional usado para separar a estação de análise do alvo auditado e manter reprodutibilidade.",
			labUse: "Mantenha a AttackBox descartável e registre comandos relevantes fora dela para repetir verificações em outros sistemas operacionais.",
			risk: "Compartilhar diretórios sensíveis do hospedeiro com a estação de teste amplia o impacto de erros de execução.",
		},
		Sistemas: {
			how: "Estrutura fundamental que conecta código de usuário, bibliotecas padrão, sistema de init e serviços ao núcleo.",
			labUse: "Compare a mesma tarefa em Windows, Linux, BSD e illumos para perceber como ABI, libc e init mudam o diagnóstico real.",
			risk: "Supor que comportamentos de glibc ou systemd valem em musl, BSD libc ou SMF leva a diagnósticos equivocados e falhas de auditoria.",
		},
		Isolamento: {
			how: "Mecanismos nativos de contenção que reduzem o que um processo consegue enxergar, gravar ou invocar após comprometimento.",
			labUse: "Combine isolamento de processos com menor privilégio de usuário para observar onde exatamente uma falha é contida pelo kernel.",
			risk: "Políticas excessivamente permissivas ou sockets privilegiados montados dentro do ambiente neutralizam a barreira de isolamento.",
		},
		Segurança: {
			how: "Controles de autenticação, autorização e políticas de acesso que governam quem pode tocar arquivos, serviços e redes.",
			labUse: "Audite sempre em duas camadas: primeiro permissões discricionárias (DAC/ACL), depois políticas obrigatórias (MAC/RBAC).",
			risk: "Misturar confiança implícita em serviços locais com falta de separação de privilégios transforma falhas pequenas em escalada total.",
		},
		Binário: {
			how: "Mitigações de compilador, loader e hardware que elevam o custo de corrupção de memória e redirecionamento de fluxo.",
			labUse: "Inspecione cabeçalhos ELF ou PE/COFF antes de testar hipóteses para confirmar exatamente quais defesas estão ativas.",
			risk: "Um único módulo legado sem PIE, RELRO ou CFG pode enfraquecer toda a postura de memória de um processo.",
		},
		Aplicação: {
			how: "Falhas e defesas na camada de lógica, API, banco de dados e navegador onde entradas externas se encontram com estado.",
			labUse: "Separe sempre validação sintática de autorização real por objeto e mantenha codificação contextual em toda saída.",
			risk: "Confiar apenas em validação no frontend ou em filtros de blacklist gera contornos triviais.",
		},
		Rede: {
			how: "Protocolos de transporte, endereçamento, criptografia mútua e filtragem de pacotes que delimitam o perímetro.",
			labUse: "Mapeie portas abertas, segmentos CIDR e regras de firewall antes e depois de cada alteração de serviço.",
			risk: "Serviços internos presos em loopback ou redes privadas ainda podem ser alcançados via SSRF ou túneis mal configurados.",
		},
	};

	const FEATURED_ARTICLES = {
		"Maquina Virtual": {
			summary: "Máquinas virtuais emulam hardware completo para que um sistema operacional convidado rode seu próprio núcleo isolado do hospedeiro.",
			deepDive: "No PolyCTF, VMs são a única forma de executar sistemas de famílias diferentes com fidelidade real, como FreeBSD, OpenBSD, NetBSD ou illumos sobre Windows ou macOS. O hipervisor intercepta instruções privilegiadas e gerencia tabelas de memória estendidas, criando uma fronteira mais espessa que um container.",
			practice: "Verifique se a aceleração de hardware (VT-x, AMD-V, WHPX, KVM, HVF ou NVMM) está ativa. Sem ela, o modo TCG emula instruções em software e torna o boot muito lento.",
			mitigations: ["Mantenha discos de VM separados de pastas pessoais.", "Use snapshots limpos antes de testes destrutivos.", "Desative encaminhamentos de porta não usados."],
		},
		Container: {
			summary: "Containers agrupam processos isolados que compartilham o mesmo núcleo do hospedeiro, entregando inicialização em segundos.",
			deepDive: "Em Linux (namespaces + cgroups), FreeBSD (Jails) e illumos (Zones), containers evitam duplicar o kernel inteiro. O custo de memória é baixo e o comportamento de usuário é autêntico, desde que a família do kernel seja compatível.",
			practice: "Nunca presuma que um container Linux isola falhas de kernel tão rigidamente quanto uma VM. Trate volumes bind-mount e modo privileged como riscos altos.",
			mitigations: ["Execute sem root sempre que possível.", "Aplique seccomp, Capsicum ou privileges(7).", "Monte sistema de arquivos raiz como somente leitura."],
		},
		libc: {
			summary: "A biblioteca padrão C traduz chamadas portáveis de programas em chamadas nativas do núcleo e implementa rotinas essenciais de memória.",
			deepDive: "Diferenças entre glibc, musl, BSD libc e illumos libc.so.1 impactam diretamente segurança e depuração. Na musl, por exemplo, a pilha padrão de threads é bem menor (128 KB), enquanto no illumos a libc.so.1 é a única ABI estável suportada.",
			practice: "Sempre confira qual libc um binário vincula com ldd ou pldd antes de comparar comportamento de alocação ou resolução DNS.",
			mitigations: ["Mantenha alocadores endurecidos atualizados.", "Evite misturar binários estáticos antigos em ambientes modernos."],
		},
		Syscall: {
			summary: "Syscalls são o canal formal pelo qual programas em modo usuário solicitam serviços privilegiados ao núcleo.",
			deepDive: "Toda leitura de arquivo, criação de processo ou abertura de socket cruza a fronteira ring 3 para ring 0. Em Linux, o número de syscall é estável na ABI; em OpenBSD e illumos, passar pela libc oficial é obrigatório para respeitar pinsyscalls e contratos de ABI.",
			practice: "Use strace (Linux), truss (FreeBSD/illumos) ou ktrace (BSDs) para observar falhas silenciosas de permissão ou caminhos errados.",
			mitigations: ["Reduza syscalls permitidas com seccomp-bpf ou pledge(2).", "Audite privilégios efetivos antes de abrir recursos críticos."],
		},
		ASLR: {
			summary: "Address Space Layout Randomization altera os endereços base de pilha, heap, bibliotecas e executável a cada nova execução.",
			deepDive: "Sozinha, a randomização não impede o bug de memória, mas obriga o atacante a descobrir endereços via vazamento de informação antes de montar cadeias de retorno confiáveis. Funciona melhor combinada com PIE, DEP/NX e Full RELRO.",
			practice: "Verifique se binários foram compilados como PIE e se o kernel mantém randomização completa ativa (randomize_va_space no Linux ou security.pax.aslr nos BSDs).",
			mitigations: ["Compile com -fPIE -pie e Full RELRO.", "Evite vazar ponteiros em logs ou respostas de erro."],
		},
		SQLi: {
			summary: "Injeção de SQL ocorre quando texto fornecido pelo usuário é interpretado como sintaxe de consulta pelo banco de dados.",
			deepDive: "Além de ler tabelas não autorizadas, SQLi pode contornar autenticação, alterar registros ou, dependendo do motor e privilégio, interagir com arquivos do servidor. A causa raiz é sempre misturar dados e código no mesmo canal textual.",
			practice: "Procure padrões de concatenação de strings em buscas, ordenação dinâmica e filtros opcionais. Teste entradas neutras que quebrem sintaxe de forma controlada.",
			mitigations: ["Use consultas parametrizadas (prepared statements).", "Aplique menor privilégio na conta do banco.", "Use lista branca para nomes de colunas e ordenações."],
		},
		IDOR: {
			summary: "Insecure Direct Object Reference (BOLA) permite acessar ou modificar registros de terceiros alterando um identificador na requisição.",
			deepDive: "É uma das falhas mais frequentes em APIs modernas porque frameworks facilitam autenticação global, mas deixam a checagem de propriedade por objeto a cargo de cada endpoint.",
			practice: "Compare respostas usando duas contas de teste distintas. Troque IDs numéricos, UUIDs ou parâmetros de organização em leitura, edição e exclusão.",
			mitigations: ["Centralize verificação de ownership no backend.", "Escopa queries SQL pelo tenant_id do token autenticado.", "Registre tentativas repetidas de acesso negado."],
		},
		SSRF: {
			summary: "Server-Side Request Forgery transforma o servidor em proxy para alcançar serviços internos invisíveis da internet.",
			deepDive: "Painéis de webhook, importadores de URL e geradores de PDF são vetores clássicos. Redirecionamentos HTTP e DNS rebinding permitem burlar validações ingênuas que olham apenas o texto da URL.",
			practice: "Confirme se a busca resolve o hostname para IP antes da conexão e se bloqueia loopback, link-local e faixas privadas RFC1918.",
			mitigations: ["Use lista branca de domínios e esquemas https.", "Valide o IP final resolvido e desative redirecionamentos cegos.", "Isole egress de rede do serviço."],
		},
		pledge: {
			summary: "pledge(2) permite que um processo OpenBSD declare ao kernel quais capacidades mínimas ainda precisa executar.",
			deepDive: "Depois da fase de inicialização, o próprio programa pode abrir mão de abrir arquivos ou sockets, reduzindo seu conjunto de promessas para algo como stdio. Se um bug futuro tentar violar a promessa, o kernel encerra o processo imediatamente.",
			practice: "Em código auditado, procure onde pledge é chamado e quais promessas ficam ativas após abrir configurações e portas.",
			mitigations: ["Combine pledge(2) com unveil(2) e separação de privilégios.", "Diminua promessas progressivamente ao longo do ciclo de vida."],
		},
		unveil: {
			summary: "unveil(2) restringe a visão do sistema de arquivos de um processo OpenBSD apenas aos caminhos declarados.",
			deepDive: "Ao contrário de chroot, unveil não exige copiar bibliotecas e dispositivos para uma nova árvore. Cada chamada adiciona um caminho com permissões explícitas (r, w, x, c) e o kernel bloqueia todo o restante.",
			practice: "Observe se a chamada final unveil(NULL, NULL) trava permanentemente a lista de caminhos acessíveis.",
			mitigations: ["Libere somente arquivos necessários ao processo.", "Combine com pledge(2) para contenção completa."],
		},
	};

	function getArticle(term) {
		if (!term) return null;
		const feat = FEATURED_ARTICLES[term.key];
		const guide = CATEGORY_GUIDES[term.cat] || CATEGORY_GUIDES.Sistemas;
		if (feat) {
			return {
				title: term.label || term.key,
				category: term.cat || "Geral",
				summary: feat.summary,
				deepDive: feat.deepDive,
				practice: feat.practice,
				mitigations: feat.mitigations,
				context: guide.labUse,
			};
		}
		return {
			title: term.label || term.key,
			category: term.cat || "Geral",
			summary: term.short || term.desc,
			deepDive: `${term.desc} ${guide.how}`,
			practice: guide.labUse,
			mitigations: [guide.risk, "Compare o comportamento real entre Windows, Linux, BSD e illumos antes de generalizar conclusões."],
			context: `Categoria: ${term.cat || "Referência técnica"}`,
		};
	}

	window.PolyGlossaryArticles = { CATEGORY_GUIDES, FEATURED_ARTICLES, getArticle };
})();
