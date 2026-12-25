(() => {
	"use strict";

	const STORAGE_KEY = "polyctf_prologue_v2";

	function createState() {
		let saved = {};
		try {
			saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
		} catch (_) {
			saved = {};
		}
		return {
			cwd: saved.cwd || "/home/recruta",
			oldCwd: "/home/recruta",
			history: Array.isArray(saved.history) ? saved.history.slice(-64) : [],
			ran: new Set(Array.isArray(saved.ran) ? saved.ran : []),
			readFiles: new Set(Array.isArray(saved.readFiles) ? saved.readFiles : []),
			solved: Boolean(saved.solved),
		};
	}

	function saveState(ctx) {
		try {
			localStorage.setItem(
				STORAGE_KEY,
				JSON.stringify({
					cwd: ctx.cwd,
					history: ctx.history.slice(-64),
					ran: Array.from(ctx.ran),
					readFiles: Array.from(ctx.readFiles),
					solved: ctx.solved,
				}),
			);
		} catch (_) {
			/* ignore storage quota errors */
		}
	}

	function registry() {
		return Object.assign({}, window.PolyPrologueCmdsCore, window.PolyPrologueCmdsSys);
	}

	function commandNames() {
		return Object.keys(registry()).sort();
	}

	function formatPrompt(cwd) {
		const pretty = cwd === "/home/recruta" ? "~" : cwd.replace(/^\/home\/recruta\//, "~/");
		return `recruta@polyctf:${pretty}$`;
	}

	function runLine(ctx, rawLine) {
		const line = String(rawLine || "").trim();
		if (!line) return { out: "", clear: false };
		if (ctx.history[ctx.history.length - 1] !== line) ctx.history.push(line);
		const env = { USER: "recruta", HOME: "/home/recruta", PWD: ctx.cwd };
		const segments = window.PolyPrologueShell.parsePipeline(line, env);
		if (!segments.length) return { out: "", clear: false };
		const cmds = registry();
		let stdin = "";
		let clear = false;
		for (let i = 0; i < segments.length; i += 1) {
			const [name, ...argv] = segments[i];
			const fn = cmds[name];
			if (!fn) {
				saveState(ctx);
				return {
					out: `sh: ${name}: comando não encontrado (digite 'help')`,
					clear: false,
				};
			}
			ctx.ran.add(name);
			const res = fn(argv, ctx, stdin) || { out: "" };
			if (res.clear) clear = true;
			stdin = res.out || "";
		}
		saveState(ctx);
		return { out: stdin, clear };
	}

	function resetState(ctx) {
		ctx.cwd = "/home/recruta";
		ctx.oldCwd = "/home/recruta";
		ctx.history = [];
		ctx.ran.clear();
		ctx.readFiles.clear();
		ctx.solved = false;
		saveState(ctx);
	}

	window.PolyPrologueFSM = {
		createState,
		runLine,
		resetState,
		commandNames,
		formatPrompt,
	};
})();
