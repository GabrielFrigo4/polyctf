(() => {
	"use strict";

	const D = window.PolyPrologueData;

	/**
	 * Resolve um caminho relativo ou absoluto contra o diretorio atual.
	 * @param {string} cwd Diretorio atual.
	 * @param {string} raw Caminho informado.
	 * @returns {string} Caminho absoluto normalizado.
	 */
	function resolve(cwd, raw) {
		let base = raw || cwd;
		if (base === "~" || base.startsWith("~/")) base = D.HOME + base.slice(1);
		const parts = (base.startsWith("/") ? base : `${cwd}/${base}`).split("/");
		const stack = [];
		parts.forEach((p) => {
			if (!p || p === ".") return;
			if (p === "..") stack.pop();
			else stack.push(p);
		});
		return `/${stack.join("/")}`;
	}

	const join = (dir, name) => (dir === "/" ? `/${name}` : `${dir}/${name}`);

	function loadDone() {
		try {
			return window.localStorage.getItem(D.STORAGE_KEY) === "1";
		} catch (_) {
			return false;
		}
	}

	function saveDone() {
		try {
			window.localStorage.setItem(D.STORAGE_KEY, "1");
		} catch (_) {
			return;
		}
	}

	/**
	 * Cria a maquina de estados finita do terminal simulado.
	 * @param {object} io Callbacks print(lines, cls), clear(), onUpdate(state).
	 * @returns {{ state: object, exec: (line: string) => void }} Instancia FSM.
	 */
	function create(io) {
		const done = loadDone();
		const state = {
			mission: done ? D.missions.length : 0,
			cwd: D.HOME,
			seen: new Set(),
			validated: false,
		};
		const dirs = (p) => D.dirs[p];
		const lsEntry = (dir, name) => {
			const full = join(dir, name);
			if (dirs(full)) return `drwxr-xr-x  root     root      ${name}/`;
			const f = D.files[full];
			return `${f.mode}  ${f.owner.padEnd(8)} ${f.group.padEnd(9)} ${name}`;
		};
		const advance = () => {
			while (
				state.mission < D.missions.length &&
				D.missions[state.mission].needs.every((k) => state.seen.has(k))
			) {
				io.print(
					`[missão ${state.mission + 1} concluída] ${D.missions[state.mission].title}`,
					"pr-ok",
				);
				state.mission += 1;
			}
			if (state.mission >= D.missions.length) saveDone();
			io.onUpdate(state);
		};
		const mark = (key) => {
			state.seen.add(key);
			advance();
		};
		const commands = {
			help: () =>
				io.print([
					"Comandos: help, clear, pwd, ls [-l] [dir], cd <dir>, cat <arq>, id, ps, ldd <bin>, trace-summary <pid>, diagnose <causa>, validate <token>, submit <flag>.",
					state.mission < D.missions.length
						? `Objetivo atual: ${D.missions[state.mission].goal}`
						: "Todas as missões concluídas.",
				]),
			clear: () => io.clear(),
			pwd: () => {
				io.print(state.cwd);
				mark("pwd");
			},
			ls: (args) => {
				const long = args.includes("-l");
				const target = resolve(
					state.cwd,
					args.find((a) => !a.startsWith("-")),
				);
				if (!dirs(target))
					return io.print(`ls: ${target}: Não é um diretório`, "pr-err");
				io.print(
					dirs(target)
						.map((n) =>
							long ? lsEntry(target, n) : dirs(join(target, n)) ? `${n}/` : n,
						)
						.join(long ? "\n" : "  "),
				);
				return mark("ls");
			},
			cd: (args) => {
				const target = resolve(state.cwd, args[0] || "~");
				if (!dirs(target)) {
					return io.print(`cd: ${args[0]}: Diretório inexistente`, "pr-err");
				}
				state.cwd = target;
				return undefined;
			},
			cat: (args) => {
				const path = resolve(state.cwd, args[0]);
				const f = D.files[path];
				if (!args[0] || !f) {
					return io.print(`cat: ${args[0] || ""}: Arquivo inexistente`, "pr-err");
				}
				if (f.denied) {
					state.seen.add("denied");
					return io.print(`cat: ${args[0]}: Permission denied`, "pr-err");
				}
				if (f.binary) {
					return io.print(
						`cat: ${args[0]}: binário ELF, use ldd ou trace-summary`,
						"pr-err",
					);
				}
				io.print(f.text);
				return path.endsWith("/briefing.txt") ? mark("cat") : undefined;
			},
			id: () => io.print(D.out.id),
			ps: () => {
				io.print(D.out.ps);
				mark("ps");
			},
			ldd: (args) => {
				if (
					!args[0] ||
					resolve(state.cwd, args[0]) !== "/srv/ledger/bin/ledger-agent"
				) {
					return io.print("uso: ldd /srv/ledger/bin/ledger-agent", "pr-err");
				}
				io.print(D.out.ldd);
				return mark("ldd");
			},
			"trace-summary": (args) => {
				if (args[0] !== "412") {
					return io.print("uso: trace-summary 412 (veja o PID no ps)", "pr-err");
				}
				io.print(D.out.trace);
				return mark("trace");
			},
			diagnose: (args) => {
				const c = D.out.causes[(args[0] || "").toLowerCase()];
				if (!c) return io.print("uso: diagnose grupo | suid | path", "pr-err");
				if (!state.seen.has("denied")) {
					return io.print(
						"Observe primeiro o erro: tente cat /srv/ledger/secret/token.",
						"pr-sys",
					);
				}
				io.print(c.text, c.ok ? "pr-ok" : "pr-err");
				return c.ok ? mark("diagnose") : undefined;
			},
			validate: (args) => {
				if (state.mission < 3) {
					return io.print(
						"validate ainda indisponível: conclua as missões anteriores.",
						"pr-sys",
					);
				}
				if (args[0] !== D.TOKEN) return io.print("validate: token recusado.", "pr-err");
				state.validated = true;
				return io.print(
					[
						"validate: token aceito.",
						`Flag do turno: ${D.FLAG}`,
						"Envie com: submit <flag>",
					],
					"pr-ok",
				);
			},
			submit: (args) => {
				if (state.mission < 3 || !state.validated) {
					return io.print(
						"submit ainda indisponível: valide o token primeiro.",
						"pr-sys",
					);
				}
				if (args[0] !== D.FLAG) return io.print("submit: flag incorreta.", "pr-err");
				io.print("Flag capturada. Conhecer o terreno é metade da vitória.", "pr-ok");
				return mark("submit");
			},
		};
		const exec = (line) => {
			io.print(`$ ${line}`, "pr-cmd");
			const [name, ...args] = line.split(/\s+/);
			const fn = Object.prototype.hasOwnProperty.call(commands, name)
				? commands[name]
				: null;
			if (fn) fn(args);
			else io.print(`${name}: comando não encontrado (digite help)`, "pr-err");
		};
		return { state, exec };
	}

	window.PolyPrologueFSM = { create, resolve, loadDone, saveDone };
})();
