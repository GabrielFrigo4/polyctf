(() => {
	"use strict";

	const STORAGE_KEY = "polyctf_prologue_v2";
	const DEFAULT_HOME = "/home/recruta";

	function createState() {
		const VFS = window.PolyPrologueVFS;
		let saved = {};
		try {
			saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
		} catch (_) {
			saved = {};
		}
		const validCwd =
			saved.cwd && VFS && VFS.NODES[saved.cwd] && VFS.NODES[saved.cwd].type === "dir"
				? saved.cwd
				: DEFAULT_HOME;
		return {
			cwd: validCwd,
			oldCwd: DEFAULT_HOME,
			history: Array.isArray(saved.history) ? saved.history.slice(-64) : [],
			ran: new Set(Array.isArray(saved.ran) ? saved.ran : []),
			readFiles: new Set(Array.isArray(saved.readFiles) ? saved.readFiles : []),
			inspected: new Set(Array.isArray(saved.inspected) ? saved.inspected : []),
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
					inspected: Array.from(ctx.inspected || []),
					solved: ctx.solved,
				}),
			);
		} catch (_) {
			/* ignore storage quota errors */
		}
	}

	function buildEnv(ctx) {
		return {
			USER: "recruta",
			HOME: DEFAULT_HOME,
			PWD: ctx.cwd,
			SHELL: "/bin/sh",
			PATH: "/usr/bin:/bin",
		};
	}

	function registry() {
		return Object.assign({}, window.PolyPrologueCmdsCore, window.PolyPrologueCmdsSys);
	}

	function commandNames() {
		return Object.keys(registry()).sort();
	}

	function formatPrompt(cwd) {
		const pretty = cwd === DEFAULT_HOME ? "~" : cwd.replace(/^\/home\/recruta\//, "~/");
		return `recruta@polyctf:${pretty}$`;
	}

	function runLine(ctx, rawLine) {
		const line = String(rawLine || "").trim();
		if (!line) return { out: "", clear: false, kind: "" };
		if (ctx.history[ctx.history.length - 1] !== line) ctx.history.push(line);
		const parsed = window.PolyPrologueShell.parsePipeline(line, buildEnv(ctx));
		if (parsed.error) {
			saveState(ctx);
			return { out: parsed.error, clear: false, kind: "err" };
		}
		if (!parsed.segments.length) return { out: "", clear: false, kind: "" };
		const cmds = registry();
		let stdin = "";
		let clear = false;
		let kind = "";
		for (let i = 0; i < parsed.segments.length; i += 1) {
			const [name, ...argv] = parsed.segments[i];
			const fn = Object.prototype.hasOwnProperty.call(cmds, name) ? cmds[name] : null;
			if (!fn) {
				saveState(ctx);
				return {
					out: `sh: ${name}: comando não encontrado (digite 'help')`,
					clear: false,
					kind: "err",
				};
			}
			ctx.ran.add(name);
			const res = fn(argv, ctx, stdin) || { out: "" };
			if (res.clear) clear = true;
			stdin = res.out || "";
			kind = res.kind || "";
		}
		saveState(ctx);
		return { out: stdin, clear, kind };
	}

	function resetState(ctx) {
		ctx.cwd = DEFAULT_HOME;
		ctx.oldCwd = DEFAULT_HOME;
		ctx.history = [];
		ctx.ran.clear();
		ctx.readFiles.clear();
		if (ctx.inspected) ctx.inspected.clear();
		ctx.solved = false;
		saveState(ctx);
	}

	window.PolyPrologueFSM = {
		createState,
		buildEnv,
		runLine,
		resetState,
		commandNames,
		formatPrompt,
	};
})();
