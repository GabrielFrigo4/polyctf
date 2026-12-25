(() => {
	"use strict";

	const TERMS = [
		{
			key: "Maquina Virtual",
			label: "Máquina Virtual (VM)",
			cat: "Infraestrutura",
			short: "Computador simulado com seu próprio núcleo de sistema operacional.",
			desc: "Emula um computador completo em cima do seu sistema principal usando um hipervisor. Tem núcleo próprio, o que garante isolamento forte entre sistemas completamente diferentes (como rodar FreeBSD dentro do Windows).",
		},
		{
			key: "Container",
			label: "Container",
			cat: "Infraestrutura",
			short: "Ambiente isolado que compartilha o núcleo do sistema hospedeiro.",
			desc: "Isola processos, arquivos e rede sem subir um segundo sistema operacional inteiro. É muito rápido e leve, mas só existe nativamente em hospedeiros que oferecem esse recurso no núcleo (Linux, FreeBSD e illumos).",
		},
		{
			key: "Hipervisor",
			label: "Hipervisor",
			cat: "Infraestrutura",
			short: "Camada que cria e gerencia máquinas virtuais.",
			desc: "Software ou recurso do processador que executa máquinas virtuais. Exemplos: KVM/QEMU no Linux, bhyve no FreeBSD, Hyper-V e WHPX no Windows, vmm no OpenBSD e NVMM no NetBSD.",
		},
		{
			key: "WHPX",
			label: "WHPX (Windows Hypervisor Platform)",
			cat: "Infraestrutura",
			short: "Aceleração de hardware para QEMU no Windows Home e Pro.",
			desc: "Interface oficial do Windows que permite ao QEMU usar virtualização por hardware sem exigir o pacote completo do Hyper-V (funciona inclusive no Windows 11 Home).",
		},
		{
			key: "KVM",
			label: "KVM (Kernel-based Virtual Machine)",
			cat: "Infraestrutura",
			short: "Módulo nativo de virtualização por hardware do núcleo Linux.",
			desc: "Transforma o próprio Linux em hipervisor de alta velocidade. Junto com o QEMU, entrega máquinas virtuais quase na velocidade nativa do processador.",
		},
		{
			key: "AttackBox",
			label: "AttackBox",
			cat: "Laboratório",
			short: "Estação de trabalho descartável de onde você audita o alvo.",
			desc: "Ambiente isolado com ferramentas de análise e rede. Em Windows, macOS, OpenBSD e NetBSD ela roda como máquina virtual; em Linux, FreeBSD e illumos você escolhe livremente entre máquina virtual ou container.",
		},
		{
			key: "libc",
			label: "libc (Biblioteca Padrão C)",
			cat: "Sistemas",
			short: "Ponte entre os programas comuns e o núcleo do sistema operacional.",
			desc: "Fornece funções essenciais como abrir arquivos, alocar memória e fazer chamadas de sistema. Cada família tem a sua: glibc ou musl no Linux, libc integrada nos BSDs e libc.so.1 no illumos.",
		},
		{
			key: "Syscall",
			label: "Chamada de Sistema (Syscall)",
			cat: "Sistemas",
			short: "Pedido formal que um programa faz ao núcleo do sistema.",
			desc: "Programas comuns não podem tocar disco ou rede diretamente. Eles pedem ao núcleo por meio de chamadas de sistema, cruzando a fronteira de segurança entre espaço de usuário e núcleo.",
		},
		{
			key: "DLL",
			label: "DLL (Biblioteca Dinâmica do Windows)",
			cat: "Sistemas",
			short: "Camadas de bibliotecas que ligam programas ao núcleo do Windows.",
			desc: "No Windows, um programa passa por uma cadeia ordenada: ucrtbase.dll (funções C) -> kernel32/kernelbase.dll (API Win32) -> ntdll.dll (porta de entrada das chamadas ao núcleo ntoskrnl.exe).",
		},
		{
			key: "SMF",
			label: "SMF (Service Management Facility)",
			cat: "Sistemas",
			short: "Gerenciador de serviços nativo do illumos.",
			desc: "Controla a inicialização, dependências e recuperação automática de serviços no illumos usando identificadores estruturados (FMRI) e comandos como svcs e svcadm.",
		},
		{
			key: "Jails",
			label: "FreeBSD Jails",
			cat: "Isolamento",
			short: "Containers nativos de sistema operacional do FreeBSD.",
			desc: "Pioneiros no isolamento em nível de sistema operacional. Cada Jail tem sua própria árvore de arquivos, processos e pilha de rede virtual (VNET), compartilhando o núcleo do FreeBSD.",
		},
		{
			key: "Zones",
			label: "illumos Zones",
			cat: "Isolamento",
			short: "Containers nativos de sistema operacional do illumos.",
			desc: "Isolam ambientes completos sobre o núcleo do illumos com rede virtual Crossbow e controle fino de recursos.",
		},
		{
			key: "DAC",
			label: "DAC (Controle de Acesso Discricionário)",
			cat: "Segurança",
			short: "Permissões clássicas de dono, grupo e outros (leitura, escrita, execução).",
			desc: "Modelo padrão Unix em que o dono de cada arquivo decide quem pode ler, alterar ou executar (modos como 0644 e 0750, além de bits especiais como SUID).",
		},
		{
			key: "MAC",
			label: "MAC (Controle de Acesso Obrigatório)",
			cat: "Segurança",
			short: "Política central imposta pelo sistema acima do dono do arquivo.",
			desc: "Mesmo que um usuário seja dono de um arquivo, o núcleo aplica regras centrais de contenção (como SELinux, AppArmor, FreeBSD MAC e NetBSD secmodel).",
		},
		{
			key: "PrivSep",
			label: "Separação de Privilégios (PrivSep)",
			cat: "Segurança",
			short: "Dividir um serviço em um monitor pequeno e um trabalhador isolado.",
			desc: "Técnica clássica de engenharia segura: o processo que fala com a rede roda sem privilégios e conversa por canal mínimo com um monitor restrito, reduzindo o impacto de falhas.",
		},
		{
			key: "SQLi",
			label: "Injeção de SQL (SQLi)",
			cat: "Aplicação",
			short: "Quando dados do usuário alteram a estrutura de uma consulta ao banco.",
			desc: "Ocorre quando o backend concatena texto recebido da requisição direto em comandos SQL em vez de usar parâmetros separados.",
		},
		{
			key: "IDOR",
			label: "IDOR / BOLA (Autorização em Nível de Objeto)",
			cat: "Aplicação",
			short: "Acessar registros de outro usuário ou organização mudando um identificador.",
			desc: "Acontece quando a API verifica que você está logado, mas esquece de confirmar se o recurso pedido pertence realmente à sua conta ou organização.",
		},
		{
			key: "ASLR",
			label: "ASLR (Randomização de Endereços)",
			cat: "Binário",
			short: "Embaralha endereços de memória a cada execução do programa.",
			desc: "Dificulta que falhas de memória acertem endereços fixos de funções ou bibliotecas, trabalhando junto com RELRO completo e proteção W^X.",
		},
	];

	function findTerm(query) {
		const q = String(query || "")
			.trim()
			.toLowerCase();
		return TERMS.find(
			(t) =>
				t.key.toLowerCase() === q ||
				t.label.toLowerCase() === q ||
				t.label.toLowerCase().includes(q),
		);
	}

	/** Render text turning [[TermKey]] tokens into clickable glossary buttons (CSP-safe). */
	function renderRichText(container, text, onTermClick) {
		container.replaceChildren();
		const src = String(text || "");
		const re = /\[\[([^\]]+)\]\]/g;
		let last = 0;
		let match;
		while ((match = re.exec(src)) !== null) {
			if (match.index > last) {
				container.append(document.createTextNode(src.slice(last, match.index)));
			}
			const raw = match[1];
			const [key, label] = raw.includes("|") ? raw.split("|", 2) : [raw, raw];
			const btn = window.PolyAPI.el(
				"button",
				{
					type: "button",
					class: "gloss-term",
					title: `Abrir definição de ${label} no Glossário`,
				},
				label,
			);
			btn.addEventListener("click", () => {
				if (onTermClick) onTermClick(key);
				else window.PolyRouter.navigate(`#almanac/${encodeURIComponent(key)}`);
			});
			container.append(btn);
			last = re.lastIndex;
		}
		if (last < src.length) {
			container.append(document.createTextNode(src.slice(last)));
		}
	}

	window.PolyGlossary = { TERMS, findTerm, renderRichText };
})();
