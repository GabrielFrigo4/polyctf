(() => {
	"use strict";

	const VFS = () => window.PolyPrologueVFS;

	const HELP_TEXT = [
		"Comandos disponíveis (Unix read-only · pipes '|', Tab, ↑/↓, Ctrl+L, Ctrl+C):",
		"  Navegação : pwd, ls [-la] [dir...], cd [dir|-|~], find [dir] [-name pat] [-type f|d]",
		"  Leitura   : cat [-|arq...], head/tail [-n N|-N], grep [-i] [-n] [-v] [-r], wc [-l|-w|-c]",
		"  Inspeção  : file, stat, strings, ldd, trace-summary <pid>",
		"  Sistema   : id, whoami, groups, uname [-a|-s|-n|-r|-m], ps [aux], ss, netstat",
		"  Privilégio: sudo [cmd], doas [cmd], su [user], exit",
		"  Sessão    : echo, env, history, clear, man [cmd], help, submit <flag>",
	].join("\n");

	const MAN_PAGES = {
		ls: "ls [-la] [dir...]\n  Lista conteúdo de diretórios. -l formato longo, -a inclui ocultos.",
		cd: "cd [dir|-|~]\n  Altera diretório atual. '-' volta ao anterior, '~' vai para /home/recruta.",
		cat: "cat [-|arq...]\n  Imprime arquivos ou stdin ('-'). Suporta pipes '|'.",
		head: "head [-n N|-N] [arq...]\n  Exibe as primeiras N linhas (padrão 10).",
		tail: "tail [-n N|-N] [arq...]\n  Exibe as últimas N linhas (padrão 10).",
		grep: "grep [-i] [-n] [-v] [-r] <padrao> [arq...]\n  Filtra linhas. -i ignora caixa, -n numera, -v inverte, -r recursivo.",
		wc: "wc [-l|-w|-c] [arq...]\n  Conta linhas (-l), palavras (-w) e bytes (-c).",
		find: "find [dir] [-name glob] [-type f|d]\n  Busca entradas no VFS respeitando permissões.",
		env: "env\n  Exibe variáveis de ambiente da sessão atual.",
		history: "history\n  Lista histórico de comandos (use ↑/↓ para navegar).",
		clear: "clear\n  Limpa a tela do terminal (atalho Ctrl+L).",
		sudo: "sudo / doas / su [root|recruta]\n  Alterna para modo root simulado (#). Use 'exit' para sair.",
		exit: "exit\n  Em root retorna a recruta ($); em recruta encerra a sessão.",
		submit: "submit FIELD{...}\n  Valida a flag da Jornada 0.",
		man: "man [comando]\n  Exibe resumo rápido de uso do comando.",
	};

	function cmdMan(argv) {
		const topic = (argv[0] || "").trim().toLowerCase();
		if (!topic) return { out: `Uso: man <comando>\nTópicos: ${Object.keys(MAN_PAGES).sort().join(", ")}` };
		const page = MAN_PAGES[topic];
		if (!page) return { out: `Não há entrada de manual para '${topic}'`, kind: "err" };
		return { out: page };
	}

	function currentUser(ctx) {
		return (ctx && ctx.user) || "recruta";
	}

	function cmdElevate(argv, ctx) {
		const target = argv[0] === "-" ? argv[1] || "root" : argv[0] || "root";
		if (target !== "root" && target !== "recruta") {
			return { out: `su: usuário '${target}' não existe neste laboratório`, kind: "err" };
		}
		ctx.user = target;
		return {
			out: target === "root"
				? "Modo root simulado ativo (#). Use 'exit' para retornar a recruta."
				: "Retornando para usuário recruta ($).",
			kind: "ok",
		};
	}

	function cmdExit(_argv, ctx) {
		if (currentUser(ctx) === "root") {
			ctx.user = "recruta";
			return { out: "logout\nRetornando para recruta ($)." };
		}
		ctx.ended = true;
		return {
			out: "Sessão encerrada. Clique em Reiniciar para abrir um novo terminal.",
			kind: "err",
		};
	}

	function cmdUname(argv) {
		const opts = window.PolyPrologueShell.parseArgs(argv).flags;
		if (opts.has("a")) {
			return { out: "Unix polyctf-lab 6.12.0-sandbox x86_64 Campo-SH" };
		}
		const parts = [];
		if (opts.has("s") || !opts.size) parts.push("Unix");
		if (opts.has("n")) parts.push("polyctf-lab");
		if (opts.has("r")) parts.push("6.12.0-sandbox");
		if (opts.has("m")) parts.push("x86_64");
		return { out: parts.join(" ") || "Unix" };
	}

	function cmdPs() {
		const rows = ["USER       PID COMMAND"];
		Object.entries(VFS().PROCS).forEach(([pid, p]) => {
			rows.push(`${p.user.padEnd(10, " ")} ${String(pid).padStart(3, " ")} ${p.cmd}`);
		});
		return { out: rows.join("\n") };
	}

	function cmdSs() {
		return {
			out: [
				"Netid State   Local Address:Port   Process",
				'tcp   LISTEN  127.0.0.1:9412       users:(("ledger-agent",pid=412))',
			].join("\n"),
		};
	}

	function cmdNetstat() {
		return {
			out: [
				"Active Internet connections (only servers)",
				"Proto Recv-Q Send-Q Local Address           Foreign Address         State       PID/Program",
				"tcp        0      0 127.0.0.1:9412          0.0.0.0:*               LISTEN      412/ledger-agent",
			].join("\n"),
		};
	}

	function cmdLdd(argv, ctx) {
		if (!argv.length) return { out: "Uso: ldd <binario>", kind: "err" };
		const target = VFS().normalize(ctx.cwd, argv[0]);
		const node = VFS().NODES[target];
		if (!node) return { out: `ldd: ${argv[0]}: Arquivo não encontrado`, kind: "err" };
		if (!node.ldd) {
			return { out: `ldd: ${argv[0]}: não é um executável dinâmico`, kind: "err" };
		}
		if (target.startsWith("/srv/ledger") && ctx.inspected) ctx.inspected.add("ledger");
		return { out: node.ldd };
	}

	function cmdTrace(argv, ctx) {
		const pid = String(argv[0] || "").trim();
		const proc = VFS().PROCS[pid];
		if (!proc) {
			return {
				out: "Uso: trace-summary <pid> (dica: veja PIDs com ps aux)",
				kind: "err",
			};
		}
		if (pid === "412" && ctx.inspected) ctx.inspected.add("ledger");
		return { out: proc.trace };
	}

	function cmdSubmit(argv, ctx) {
		const supplied = (argv[0] || "").trim();
		if (!supplied) return { out: "Uso: submit FIELD{...}", kind: "err" };
		if (supplied === VFS().FLAG) {
			ctx.solved = true;
			return {
				out: "✔ Flag validada! Jornada 0 concluída: você dominou reconhecimento, permissões e busca no terreno.",
				kind: "ok",
			};
		}
		return {
			out: "✖ Flag incorreta. Dica: procure arquivos legíveis em /srv/ledger/pub com find ou grep -r.",
			kind: "err",
		};
	}

	window.PolyPrologueCmdsSys = {
		id: (_a, ctx) => ({
			out: currentUser(ctx) === "root"
				? "uid=0(root) gid=0(root) groups=0(root)"
				: "uid=1000(recruta) gid=1000(recruta) groups=1000(recruta)",
		}),
		whoami: (_a, ctx) => ({ out: currentUser(ctx) }),
		groups: (_a, ctx) => ({ out: currentUser(ctx) }),
		sudo: (_a, ctx) => cmdElevate(["root"], ctx),
		doas: (_a, ctx) => cmdElevate(["root"], ctx),
		su: cmdElevate,
		exit: cmdExit,
		uname: cmdUname,
		ps: cmdPs,
		ss: cmdSs,
		netstat: cmdNetstat,
		ldd: cmdLdd,
		"trace-summary": cmdTrace,
		history: (_a, ctx) => ({
			out: ctx.history
				.map((cmd, idx) => `${String(idx + 1).padStart(3, " ")}  ${cmd}`)
				.join("\n"),
		}),
		clear: () => ({ out: "", clear: true }),
		man: cmdMan,
		help: () => ({ out: HELP_TEXT }),
		submit: cmdSubmit,
	};
})();
