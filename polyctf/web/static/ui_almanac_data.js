(() => {
	"use strict";

	const CANONICAL_OS = [
		{ id: "windows", name: "Windows", arch: "NT / Win32 / WHPX", abi: "ucrtbase -> kernel32 -> ntdll -> ntoskrnl", mitigations: "QEMU + WHPX, AppContainer, DEP / CFG / ASLR" },
		{ id: "linux", name: "Linux", arch: "FHS / systemd ou OpenRC", abi: "glibc (ptmalloc2) ou musl (mallocng)", mitigations: "namespaces, cgroups, seccomp, SELinux / AppArmor" },
		{ id: "freebsd", name: "FreeBSD", arch: "Base integrada + /usr/local", abi: "libc na mesma árvore do kernel", mitigations: "Jails / Bastille, Capsicum, MAC Framework" },
		{ id: "openbsd", name: "OpenBSD", arch: "Base minimalista + rc.d", abi: "libc + pinsyscalls / W^X estrito", mitigations: "pledge(2), unveil(2), retguard, chroot" },
		{ id: "netbsd", name: "NetBSD", arch: "Base portável + /usr/pkg", abi: "libc unificada + PaX", mitigations: "PaX MPROTECT/ASLR/Segvguard, Veriexec" },
		{ id: "illumos", name: "illumos", arch: "SVR4 + /opt + SMF", abi: "libc.so.1 (única ABI oficial)", mitigations: "Zones, privileges(7), RBAC" },
	];

	const SYSTEM_ARTICLES = {
		windows: {
			id: "windows",
			title: "Windows NT (11 / Server)",
			summary: "Sistema corporativo construído sobre o núcleo NT com foco em compatibilidade binária, identidade centralizada e virtualização integrada via WHPX/Hyper-V.",
			architecture: "A camada de usuário não chama o kernel diretamente. Aplicações Win32 passam por ucrtbase.dll e kernel32/kernelbase.dll até chegar em ntdll.dll, que executa a transição para ntoskrnl.exe. Serviços são orquestrados pelo SCM e o isolamento moderno usa Tokens, SIDs, ACLs e AppContainer.",
			mitigations: [
				"DEP / NX e ASLR obrigatórios em executáveis modernos PE/COFF.",
				"Control Flow Guard (CFG) validando destinos de chamadas indiretas.",
				"AppContainer e níveis de integridade para isolar processos expostos.",
				"Logs ricos em Event Viewer (wevtutil / Get-WinEvent) e regras de firewall nativas.",
			],
			notes: "No laboratório, observe sempre permissões de serviço (sc.exe qc), privilégios de token (whoami /priv) e ACLs com icacls antes de levantar hipóteses.",
			commands: ["whoami /all", "Get-Service | Where-Object Status -eq Running", "Get-NetTCPConnection -State Listen", "icacls C:\\caminho"],
		},
		linux: {
			id: "linux",
			title: "Linux (GNU/glibc, musl e imutáveis)",
			summary: "Ecossistema modular onde o mesmo kernel atende desde containers Alpine abaixo de 10 MB até servidores enterprise com SELinux e clusters Talos imutáveis.",
			architecture: "O kernel Linux expõe syscalls diretamente sob ABI estável. Acima dele variam libc (glibc ou musl), userland (GNU, BusyBox ou FreeBSD no Chimera), init (systemd, OpenRC, runit, dinit ou machined) e formato de pacotes (deb, rpm, apk, pacman, xbps).",
			mitigations: [
				"Namespaces e cgroups v2 para contenção e cota de recursos em containers.",
				"seccomp-bpf filtrando chamadas de sistema permitidas por processo.",
				"MAC via SELinux (RHEL/Fedora/Amazon) ou AppArmor (Debian/Ubuntu).",
				"Hardening ELF: PIE, Full RELRO, Stack Canary e NX.",
			],
			notes: "Não assuma que comportamento de glibc ou systemd vale em todas as distros. Confirme sempre init, libc e política MAC ativa antes de depurar.",
			commands: ["id && uname -a", "ss -tulpn", "getcap -r / 2>/dev/null", "systemctl list-units --type=service"],
		},
		freebsd: {
			id: "freebsd",
			title: "FreeBSD",
			summary: "Sistema 4.4BSD completo onde kernel e userland evoluem no mesmo repositório, com foco em previsibilidade, ZFS, DTrace e Jails.",
			architecture: "Separa rigidamente o sistema base (/etc, /bin, /usr/lib) de pacotes de terceiros (/usr/local/etc, /usr/local/bin). O gerenciamento de serviços usa scripts rc.d e sysrc, enquanto Jails e VNET oferecem containers nativos robustos.",
			mitigations: [
				"Jails nativas e Bastille com isolamento de filesystem, processos e rede.",
				"Capsicum colocando processos em modo restrito baseado em descritores.",
				"MAC Framework extensível e W^X configurável.",
				"Firewall PF e DTrace para observabilidade profunda sem recompilar.",
			],
			notes: "Use sockstat -46l para auditar portas abertas rapidamente e jls para identificar Jails em execução.",
			commands: ["sockstat -46l", "service -e", "sysrc -a", "jls -v"],
		},
		openbsd: {
			id: "openbsd",
			title: "OpenBSD",
			summary: "Referência mundial em engenharia defensiva, auditoria contínua e simplicidade. Origem do OpenSSH, PF, LibreSSL e doas.",
			architecture: "O projeto prioriza correção de código sobre otimizações agressivas. Serviços são gerenciados via rcctl e executam quase sempre com Privilege Separation em chroot, combinando políticas declarativas diretas no kernel.",
			mitigations: [
				"pledge(2) restringindo dinamicamente quais syscalls o processo ainda pode usar.",
				"unveil(2) escondendo todo o restante do filesystem fora dos caminhos liberados.",
				"W^X estrito, pinsyscalls, retguard e malloc aleatório (otto malloc).",
				"PF como firewall stateful simples e auditável em /etc/pf.conf.",
			],
			notes: "OpenBSD não inclui readelf na base padrão; prefira objdump, file, ldd e strings. Sempre confira /etc/doas.conf e flags de montagem (wxallowed/nosuid).",
			commands: ["netstat -anf inet", "rcctl ls on", "cat /etc/doas.conf", "pfctl -sr"],
		},
		netbsd: {
			id: "netbsd",
			title: "NetBSD",
			summary: "Conhecido pela portabilidade extrema e limpeza de arquitetura, traz o ecossistema pkgsrc e mitigações PaX integradas ao núcleo.",
			architecture: "Mantém separação clara entre base (/etc, /usr) e pacotes via pkgsrc (/usr/pkg). Seu hipervisor NVMM oferece virtualização leve, enquanto Veriexec protege integridade de executáveis.",
			mitigations: [
				"PaX MPROTECT impedindo criação ou modificação arbitrária de páginas executáveis.",
				"PaX ASLR e Segvguard dificultando força bruta de endereços.",
				"Veriexec garantindo execução apenas de arquivos com assinatura/hash esperado.",
				"Firewall NPF configurado em /etc/npf.conf.",
			],
			notes: "Use sysctl security.pax e paxctl -v para conferir se uma exceção de memória foi aplicada a algum binário específico.",
			commands: ["netstat -anf inet", "sysctl security.pax", "service -e", "npfctl show"],
		},
		illumos: {
			id: "illumos",
			title: "illumos (OmniOS)",
			summary: "Sucessor aberto do OpenSolaris com DNA SVR4, trazendo ZFS nativo, DTrace, SMF, Zones e uma das ABIs mais estáveis do mundo Unix.",
			architecture: "A libc.so.1 é a única ABI oficial para chamadas de sistema. Serviços são administrados pelo SMF via identificadores FMRI (svcs/svcadm), e pacotes adicionais ficam em /opt/ooce ou pkgsrc.",
			mitigations: [
				"Zones nativas e branded zones (incluindo LX e bhyve) com rede Crossbow.",
				"privileges(7) substituindo o tudo-ou-nada do root por privilégios granulares.",
				"RBAC declarativo em /etc/security/exec_attr e user_attr.",
				"Observabilidade avançada com ppriv, pldd, pmap e elfdump.",
			],
			notes: "Use svcs -a e svcs -L <fmri> para diagnosticar serviços e ppriv -l para inspecionar exatamente o que um processo pode fazer.",
			commands: ["netstat -anP tcp", "svcs -a", "ppriv -l", "zoneadm list -cv"],
		},
	};

	const TOOLS_REF = [
		[
			"AttackBox (Containers & VMs)",
			[
				["windows", "Windows", "QEMU + WHPX / Hyper-V para VMs; WSL2, Podman e Docker para containers Linux."],
				["linux", "Linux", "QEMU + KVM para VMs completas; Incus, Docker e Podman para containers nativos."],
				["freebsd", "FreeBSD", "bhyve para VMs; Jails, Bastille e Podman/ocijail para containers nativos."],
				["openbsd", "OpenBSD", "vmm / vmctl para VMs leves com foco em isolamento."],
				["netbsd", "NetBSD", "QEMU + NVMM para VMs aceleradas por hardware."],
				["omnios", "illumos", "bhyve nativo para VMs; Zones e LX zones para containers nativos."],
			],
		],
		[
			"Enumeração de Rede",
			[
				["windows", "Windows", "Get-NetTCPConnection, netstat -ano, Test-NetConnection, curl.exe -i."],
				["linux", "Linux", "ss -tulpn, ip a, curl -i, nc / socat."],
				["freebsd", "FreeBSD", "sockstat -46l, ifconfig, curl -i, nc."],
				["openbsd", "OpenBSD", "netstat -anf inet, fstat, ifconfig, nc / ftp -o-."],
				["netbsd", "NetBSD", "netstat -anf inet, fstat, ifconfig, nc."],
				["omnios", "illumos", "netstat -anP tcp, dladm show-link, ipadm, curl -i."],
			],
		],
		[
			"Inspeção de Sistema",
			[
				["windows", "Windows", "whoami /all, Get-Process, Get-Service, icacls, Get-WinEvent / wevtutil."],
				["linux", "Linux", "id, ps aux, find / -perm -4000, stat, /var/log e journalctl."],
				["freebsd", "FreeBSD", "id, ps aux, service -e, sysrc -a, sockstat, kldstat, /var/log/messages."],
				["openbsd", "OpenBSD", "id, ps aux, rcctl ls on, mount (wxallowed/nosuid), /etc/doas.conf."],
				["netbsd", "NetBSD", "id, ps aux, service -e, sysctl security.pax, modstat."],
				["omnios", "illumos", "id, ps -ef, svcs -a, ppriv -l, zoneadm list -cv, /var/adm/messages."],
			],
		],
		[
			"Análise Binária",
			[
				["windows", "Windows", "dumpbin /headers /imports, sigcheck, objdump -p (PE/COFF: ASLR / DEP / CFG)."],
				["linux", "Linux", "file, ldd, readelf -l/-d, objdump, strings (PIE / NX / Canary / RELRO)."],
				["freebsd", "FreeBSD", "file, ldd, llvm-readelf, procstat -vm, strings (Capsicum / W^X)."],
				["openbsd", "OpenBSD", "file, ldd, objdump, strings (sem readelf na base; retguard / pinsyscalls / W^X)."],
				["netbsd", "NetBSD", "file, ldd, readelf, paxctl -v (PaX MPROTECT / ASLR / Segvguard)."],
				["omnios", "illumos", "file, pldd, elfdump, dump, pmap (ELF + privileges(7))."],
			],
		],
		[
			"Serviços e Privilégios",
			[
				["windows", "Windows", "Get-Service, sc.exe qc <svc>, whoami /priv, icacls."],
				["linux", "Linux", "systemctl list-units, rc-status (OpenRC), sudo -l / doas, getcap -r /."],
				["freebsd", "FreeBSD", "service -e, sysrc -a, doas / sudo, jls / bastille list."],
				["openbsd", "OpenBSD", "rcctl ls on, /etc/doas.conf, pledge(2) / unveil(2)."],
				["netbsd", "NetBSD", "service -e, /etc/rc.conf, /usr/pkg/etc/doas.conf, sysctl security.pax."],
				["omnios", "illumos", "svcs -a, svcadm, ppriv, zoneadm list -cv, /etc/security/exec_attr."],
			],
		],
		[
			"Isolamento, Logs e Firewall",
			[
				["windows", "Windows", "wevtutil qe, Get-WinEvent, Get-NetFirewallRule, AppContainer / Job Objects."],
				["linux", "Linux", "journalctl -u, /var/log, nft list ruleset / ufw, unshare / ip netns."],
				["freebsd", "FreeBSD", "/var/log/messages, pfctl -sr, jexec <jail>, VNET."],
				["openbsd", "OpenBSD", "/var/log/messages, pfctl -sr (/etc/pf.conf), chroot."],
				["netbsd", "NetBSD", "/var/log/messages, npfctl show (/etc/npf.conf), veriexecctl."],
				["omnios", "illumos", "svcs -L <fmri>, /var/adm/messages, ipfstat -io, zlogin / dladm."],
			],
		],
	];

	const DIFF_PT = { sandbox: "Sandbox", tutorial: "Tutorial", easy: "Fácil", medium: "Médio", hard: "Difícil" };
	const DIFF_RANK = { sandbox: 0, tutorial: 1, easy: 2, medium: 3, hard: 4 };
	const FOCUS_PT = { frontend: "Frontend", backend: "Backend", logic: "Lógica", os: "SO", network: "Rede", binary: "Binário", elf: "ELF", sqli: "SQLi", ssrf: "SSRF", fullstack: "Full-Stack" };

	window.PolyAlmanacData = { CANONICAL_OS, SYSTEM_ARTICLES, TOOLS_REF, DIFF_PT, DIFF_RANK, FOCUS_PT };
})();
