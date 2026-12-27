(() => {
	"use strict";

	const COLS = ["key", "label", "cat", "short", "desc"];
	const ROWS = [
		["Maquina Virtual", "Máquina Virtual (VM)", "Infraestrutura", "Computador simulado com núcleo próprio de sistema operacional.", "Emula um computador completo via hipervisor, garantindo isolamento forte entre sistemas distintos como FreeBSD dentro do Windows."],
		["Container", "Container", "Infraestrutura", "Ambiente isolado que compartilha o núcleo do hospedeiro.", "Isola processos, sistema de arquivos e rede sem iniciar um segundo núcleo. Rápido e leve quando hospedeiro e convidado compartilham o mesmo kernel."],
		["Hipervisor", "Hipervisor", "Infraestrutura", "Camada que cria e gerencia máquinas virtuais.", "Coordena virtualização de CPU, memória e dispositivos. Exemplos: KVM/QEMU (Linux), bhyve (FreeBSD e illumos), WHPX/Hyper-V (Windows), vmm (OpenBSD), NVMM (NetBSD) e HVF (macOS)."],
		["WHPX", "WHPX (Windows Hypervisor Platform)", "Infraestrutura", "Aceleração de hardware para QEMU no Windows Home e Pro.", "API oficial do Windows que libera virtualização por hardware para hipervisores de terceiros sem exigir o conjunto completo de ferramentas do Hyper-V."],
		["KVM", "KVM (Kernel-based Virtual Machine)", "Infraestrutura", "Módulo nativo de virtualização por hardware do kernel Linux.", "Transforma o Linux em hipervisor tipo 1/2 integrado, entregando desempenho próximo ao nativo quando combinado com QEMU."],
		["bhyve", "bhyve", "Infraestrutura", "Hipervisor nativo do FreeBSD portado para illumos.", "Executa máquinas virtuais x86_64 com baixo overhead e suporte a dispositivos virtio, sendo base de laboratórios BSD e branded zones no illumos."],
		["NVMM", "NVMM (NetBSD Virtual Machine Monitor)", "Infraestrutura", "Camada leve de virtualização por hardware do NetBSD.", "Fornece aceleração minimalista e auditável para QEMU no NetBSD sem inflar o núcleo com código desnecessário."],
		["HVF", "HVF (Hypervisor.framework)", "Infraestrutura", "Framework nativo de virtualização por hardware do macOS.", "Permite ao QEMU e a ferramentas de containers executarem convidados acelerados por hardware em processadores Intel e Apple Silicon."],
		["AttackBox", "AttackBox", "Laboratório", "Estação descartável usada para auditar o alvo.", "Ambiente isolado com ferramentas de rede, depuração e análise binária. Roda como VM em Windows, macOS, OpenBSD e NetBSD, ou VM/container em Linux, FreeBSD e illumos."],
		["Namespaces", "Linux Namespaces", "Isolamento", "Recurso do kernel Linux que particiona recursos globais.", "Separa PID, rede, montagem, IPC, UTS e usuários para que cada processo enxergue uma visão isolada do sistema."],
		["cgroups", "cgroups (Control Groups)", "Isolamento", "Controle e contabilidade de CPU, memória e I/O no Linux.", "Limita consumo de recursos por grupo de processos, evitando que um container ou serviço monopolize o hospedeiro."],
		["OCI", "OCI (Open Container Initiative)", "Infraestrutura", "Especificação aberta de imagens e runtimes de containers.", "Define formatos padronizados para empacotar e executar containers de forma interoperável entre Docker, Podman e Incus."],
		["libc", "libc (Biblioteca Padrão C)", "Sistemas", "Ponte entre programas de usuário e o kernel.", "Implementa funções básicas como I/O, alocação e wrappers de syscalls. Exemplos: glibc e musl no Linux, libc integrada nos BSDs e libc.so.1 no illumos."],
		["Syscall", "Chamada de Sistema (Syscall)", "Sistemas", "Pedido formal de um programa ao núcleo do sistema.", "Permite cruzar a fronteira usuário/kernel para abrir arquivos, criar processos ou abrir sockets com verificação de privilégio."],
		["ABI", "ABI (Application Binary Interface)", "Sistemas", "Contrato binário entre módulos compilados e o sistema.", "Define convenções de chamada, registradores, alinhamento de memória e número de syscalls garantindo compatibilidade entre binários e bibliotecas."],
		["DLL", "DLL (Dynamic Link Library)", "Sistemas", "Camadas dinâmicas que ligam apps ao kernel do Windows.", "A cadeia padrão segue ucrtbase.dll -> kernel32/kernelbase.dll -> ntdll.dll -> ntoskrnl.exe, separando API Win32 de Native API."],
		["PE", "PE/COFF (Portable Executable)", "Binário", "Formato padrão de executáveis e DLLs no Windows.", "Organiza cabeçalhos, seções, tabela de importação (IAT), relocações e flags de mitigação como ASLR, DEP e CFG."],
		["ELF", "ELF (Executable and Linkable Format)", "Binário", "Formato de executáveis e bibliotecas em Linux, BSD e illumos.", "Contém cabeçalhos de programa e seção, símbolos, relocações e segmentos que guiam o loader dinâmico e mitigações como PIE e RELRO."],
		["SMF", "SMF (Service Management Facility)", "Sistemas", "Gerenciador de serviços nativo do illumos.", "Administra boot, dependências, reinício automático e logs por meio de FMRIs, com comandos como svcs e svcadm."],
		["systemd", "systemd", "Sistemas", "Sistema de init e gerenciador de serviços Linux.", "Unifica boot paralelo, units, sockets, timers, namespaces por serviço e logs estruturados no journalctl."],
		["OpenRC", "OpenRC", "Sistemas", "Sistema de init baseado em dependências e scripts.", "Leve e auditável, usado por Alpine, Gentoo e variantes sem systemd como Devuan e Artix."],
		["runit", "runit", "Sistemas", "Init minimalista com supervisão contínua de processos.", "Substitui scripts complexos por diretórios de serviço simples e supervisão estável no Void Linux e opções do Devuan/Artix."],
		["dinit", "dinit", "Sistemas", "Gerenciador de serviços moderno focado em dependências.", "Adotado pelo Chimera Linux e disponível no Artix por combinar boot rápido com código compacto."],
		["Jails", "FreeBSD Jails", "Isolamento", "Containers nativos pioneiros do FreeBSD.", "Isolam raiz de arquivos, processos, usuários e rede virtual (VNET) sobre o mesmo kernel FreeBSD."],
		["Zones", "illumos Zones", "Isolamento", "Containers nativos do sistema operacional illumos.", "Fornecem ambientes isolados completos com pilha de rede Crossbow, controle de recursos e opção de branded zones."],
		["seccomp", "seccomp-bpf", "Isolamento", "Filtro de chamadas de sistema no kernel Linux.", "Aplica programas BPF para restringir quais syscalls um processo pode invocar, reduzindo a superfície de ataque após uma invasão."],
		["Capsicum", "Capsicum", "Isolamento", "Framework de capacidades nativo do FreeBSD.", "Coloca processos em modo de capacidade, restringindo acesso global ao sistema de arquivos e permitindo apenas descritores já autorizados."],
		["pledge", "pledge(2)", "Isolamento", "Restrição declarativa de syscalls no OpenBSD.", "Permite que um programa informe ao kernel quais promessas (stdio, inet, rpath) ainda precisa, matando o processo se sair desse limite."],
		["unveil", "unveil(2)", "Isolamento", "Restrição seletiva de caminhos no OpenBSD.", "Esconde todo o restante do sistema de arquivos fora dos caminhos explicitamente liberados com permissões r, w, x ou c."],
		["AppContainer", "AppContainer", "Isolamento", "Sandbox nativa de processos no Windows.", "Limita acesso a arquivos, registro, rede e objetos do kernel usando capacidades explícitas e tokens de baixa integridade."],
		["DAC", "DAC (Controle de Acesso Discricionário)", "Segurança", "Permissões clássicas de dono, grupo e outros.", "No modelo Unix, o dono controla leitura, escrita e execução (0644, 0750), além de bits especiais como SUID, SGID e sticky bit."],
		["MAC", "MAC (Controle de Acesso Obrigatório)", "Segurança", "Política central imposta pelo kernel acima do dono.", "Define limites inegociáveis mesmo para root ou donos de arquivo, via SELinux, AppArmor, FreeBSD MAC ou NetBSD secmodel."],
		["SELinux", "SELinux", "Segurança", "Implementação MAC por rótulos no kernel Linux.", "Associa contextos de tipo e papel a processos e arquivos, bloqueando operações fora da política enforcing mesmo se um serviço for comprometido."],
		["AppArmor", "AppArmor", "Segurança", "Implementação MAC por caminhos no Linux.", "Usa perfis legíveis por humanos baseados em caminhos de arquivo e capacidades, comum no Ubuntu e Debian."],
		["SUID", "SUID (Set User ID)", "Segurança", "Bit que executa um binário com privilégios do dono.", "Muito útil para ferramentas legítimas como passwd, mas perigoso quando mal configurado em scripts ou binários com shell escape."],
		["PrivSep", "Separação de Privilégios (PrivSep)", "Segurança", "Arquitetura que divide monitor privilegiado e worker isolado.", "O processo exposto à rede roda sem privilégios em chroot ou sandbox, reduzindo drasticamente o impacto de falhas de parsing."],
		["RBAC", "RBAC (Controle de Acesso por Papéis)", "Segurança", "Concede permissões a funções em vez de usuários soltos.", "Facilita auditoria e menor privilégio em sistemas corporativos, clusters Kubernetes e perfis exec_attr no illumos."],
		["Kerberos", "Kerberos", "Segurança", "Protocolo de autenticação baseado em tickets criptografados.", "Base do Active Directory no Windows e ambientes corporativos, evitando envio de senhas em texto claro pela rede."],
		["SID", "SID e ACL (Windows)", "Segurança", "Identificadores de segurança e listas de controle de acesso.", "Cada conta ou grupo no Windows recebe um SID único; ACLs em arquivos, registro e serviços definem permissões granulares."],
		["ASLR", "ASLR (Randomização de Endereços)", "Binário", "Embaralha endereços de memória a cada execução.", "Dificulta que exploits acertem endereços fixos de pilha, heap ou libc, atuando em conjunto com PIE e NX."],
		["DEP", "DEP / NX (No-Execute)", "Binário", "Impede execução de código em páginas de dados.", "Marca pilha e heap como não executáveis pelo hardware, obrigando atacantes a recorrência indireta como ROP."],
		["PIE", "PIE (Position-Independent Executable)", "Binário", "Permite carregar o executável principal em endereço aleatório.", "Essencial para que o ASLR proteja não só bibliotecas dinâmicas, mas também o código e os dados globais do próprio binário."],
		["RELRO", "RELRO (Relocation Read-Only)", "Binário", "Protege a tabela GOT contra sobrescrita em runtime.", "No modo Full RELRO, o loader resolve símbolos antes de entregar controle ao programa e torna a tabela somente leitura."],
		["Canary", "Stack Canary", "Binário", "Valor sentinela que detecta estouro de pilha.", "Colocado antes do endereço de retorno; se alterado por buffer overflow, o processo aborta antes de redirecionar o fluxo."],
		["CFG", "CFG (Control Flow Guard)", "Binário", "Valida alvos de chamadas indiretas no Windows.", "Verifica em tempo de execução se um ponteiro de função aponta para um destino válido catalogado pelo compilador."],
		["WxX", "W^X (Write XOR Execute)", "Binário", "Regra que impede páginas graváveis e executáveis ao mesmo tempo.", "Pilares de segurança no OpenBSD e sistemas modernos para barrar injeção direta de shellcode em memória."],
		["PaX", "PaX (MPROTECT / ASLR)", "Binário", "Conjunto de mitigações de memória popular no NetBSD.", "Controla transições perigosas de permissão de memória e fortalece randomização de endereços por meio de paxctl."],
		["SQLi", "Injeção de SQL (SQLi)", "Aplicação", "Dados do usuário alterando a estrutura de queries SQL.", "Surge quando strings vindas da requisição são concatenadas ao comando SQL em vez de usar consultas parametrizadas."],
		["IDOR", "IDOR / BOLA", "Aplicação", "Acesso indevido trocando o identificador de um objeto.", "Ocorre quando a API autentica o usuário, mas falha ao validar se ele possui autorização sobre o recurso solicitado."],
		["SSRF", "SSRF (Server-Side Request Forgery)", "Aplicação", "Induzir o servidor a acessar URLs internas ou externas.", "Acontece quando URLs fornecidas pelo usuário não passam por lista branca, bloqueio de loopback/RFC1918 e validação pós-DNS."],
		["XSS", "XSS (Cross-Site Scripting)", "Aplicação", "Execução de script no navegador por falta de escape.", "Permite ler estado da sessão ou executar ações como a vítima quando entradas não confiáveis entram diretamente no DOM ou HTML."],
		["CSP", "CSP (Content Security Policy)", "Aplicação", "Cabeçalho HTTP que restringe origens executáveis no navegador.", "Reduz impacto de XSS bloqueando scripts inline não autorizados e controlando fontes de imagem, estilo e conexões."],
		["CSRF", "CSRF (Cross-Site Request Forgery)", "Aplicação", "Forjar ações autenticadas usando cookies automáticos.", "Mitigado com cookies SameSite, tokens anti-CSRF imprevisíveis e verificação estrita dos cabeçalhos Origin e Referer."],
		["mTLS", "mTLS (TLS Mútuo)", "Rede", "Autenticação criptográfica bidirecional entre cliente e servidor.", "Ambos os lados apresentam certificados válidos, padrão em malhas de serviço, APIs administrativas e Talos Linux."],
		["JWT", "JWT (JSON Web Token)", "Aplicação", "Token compacto assinado para identidade e claims.", "Requer validação estrita do algoritmo permitido, assinatura, emissor e expiração para evitar falsificação ou escalada."],
		["CIDR", "CIDR (Roteamento sem Classe)", "Rede", "Notação de sub-redes e máscaras como 10.0.0.0/24.", "Define exatamente quais IPs pertencem a uma rede de laboratório, firewall ou política de bloqueio contra SSRF."],
		["PF", "PF e nftables", "Rede", "Firewalls de pacotes stateful em BSD e Linux.", "Filtragem baseada em estado de conexão, NAT e isolamento de segmentos de rede em OpenBSD, FreeBSD e distribuições Linux modernas."],
	];

	const TERMS = ROWS.map((row) => {
		const obj = {};
		COLS.forEach((k, i) => { obj[k] = row[i]; });
		return obj;
	});

	const ALIASES = {
		jail: "Jails", jails: "Jails",
		vm: "Maquina Virtual", "máquina virtual": "Maquina Virtual", "maquina virtual": "Maquina Virtual",
		"contêiner": "Container", conteiner: "Container", containers: "Container", "contêineres": "Container",
		zone: "Zones", zones: "Zones",
		nx: "DEP", dep: "DEP", "w^x": "WxX", wx: "WxX",
		bola: "IDOR", "stack canary": "Canary", "pe/coff": "PE",
		nftables: "PF", pf: "PF",
	};

	function findTerm(query) {
		const q = String(query || "").trim().toLowerCase();
		if (!q) return undefined;
		const aliasKey = ALIASES[q];
		if (aliasKey) {
			const hit = TERMS.find((t) => t.key === aliasKey);
			if (hit) return hit;
		}
		return (
			TERMS.find((t) => t.key.toLowerCase() === q) ||
			TERMS.find((t) => t.label.toLowerCase() === q) ||
			TERMS.find((t) => t.label.toLowerCase().includes(q))
		);
	}

	function renderRichText(container, text, onTermClick) {
		container.replaceChildren();
		const src = String(text || "");
		const re = /\[\[([^\]]+)\]\]/g;
		let last = 0;
		let match;
		while ((match = re.exec(src)) !== null) {
			if (match.index > last) container.append(document.createTextNode(src.slice(last, match.index)));
			const raw = match[1];
			const [key, label] = raw.includes("|") ? raw.split("|", 2) : [raw, raw];
			const resolved = findTerm(key);
			const resolvedKey = (resolved && resolved.key) || key;
			const btn = window.PolyAPI.el("button", {
				type: "button",
				class: "gloss-term",
				title: `Abrir definição de ${label} no Glossário`,
			}, label);
			btn.addEventListener("click", () => {
				if (onTermClick) onTermClick(resolvedKey);
				else window.PolyRouter.navigate(`#almanac/${encodeURIComponent(resolvedKey)}`);
			});
			container.append(btn);
			last = re.lastIndex;
		}
		if (last < src.length) container.append(document.createTextNode(src.slice(last)));
	}

	window.PolyGlossary = { TERMS, findTerm, renderRichText, renderWithGlossary: renderRichText };
})();
