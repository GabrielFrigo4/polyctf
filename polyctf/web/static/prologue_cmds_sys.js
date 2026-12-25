(() => {
	"use strict";

	const VFS = () => window.PolyPrologueVFS;

	const HELP_TEXT = [
		"Comandos disponíveis (BusyBox-JS · suporta pipes '|' e Tab):",
		"  Navegação : pwd, ls [-la], cd [dir|-|~], find [dir] [-name pat] [-type f|d]",
		"  Leitura   : cat, head [-n N], tail [-n N], grep [-i] [-n], file, stat, strings",
		"  Sistema   : id, whoami, groups, uname [-a], ps [aux], ss, ldd <bin>, trace-summary <pid>",
		"  Sessão    : echo, env, history, clear, help, submit <flag>",
	].join("\n");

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

	function cmdLdd(argv, ctx) {
		if (!argv.length) return { out: "Uso: ldd <binario>" };
		const target = VFS().normalize(ctx.cwd, argv[0]);
		const node = VFS().NODES[target];
		if (!node || !node.ldd) return { out: `ldd: ${argv[0]}: não é um executável dinâmico` };
		return { out: node.ldd };
	}

	function cmdTrace(argv) {
		const pid = String(argv[0] || "").trim();
		const proc = VFS().PROCS[pid];
		if (!proc) return { out: "Uso: trace-summary <pid> (dica: veja PIDs com ps aux)" };
		return { out: proc.trace };
	}

	function cmdSubmit(argv, ctx) {
		const supplied = (argv[0] || "").trim();
		if (!supplied) return { out: "Uso: submit SUNTZU{...}" };
		if (supplied === VFS().FLAG) {
			ctx.solved = true;
			return {
				out: "✔ Flag validada! Jornada 0 concluída: você dominou reconhecimento, permissões e busca no terreno.",
			};
		}
		return {
			out: "✖ Flag incorreta. Dica: procure arquivos legíveis em /srv/ledger/pub com find ou grep.",
		};
	}

	window.PolyPrologueCmdsSys = {
		id: () => ({ out: "uid=1000(recruta) gid=1000(recruta) groups=1000(recruta)" }),
		whoami: () => ({ out: "recruta" }),
		groups: () => ({ out: "recruta" }),
		uname: (a) => ({
			out: a.includes("-a")
				? "Linux polyctf-lab 6.12.0-sandbox x86_64 BusyBox-JS"
				: "Linux",
		}),
		ps: cmdPs,
		ss: cmdSs,
		netstat: cmdSs,
		ldd: cmdLdd,
		"trace-summary": cmdTrace,
		history: (_a, ctx) => ({
			out: ctx.history
				.map((cmd, idx) => `${String(idx + 1).padStart(3, " ")}  ${cmd}`)
				.join("\n"),
		}),
		clear: () => ({ out: "", clear: true }),
		help: () => ({ out: HELP_TEXT }),
		submit: cmdSubmit,
	};
})();
