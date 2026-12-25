(() => {
	"use strict";

	const VFS = () => window.PolyPrologueVFS;

	function expandVars(tok, env) {
		return tok.replace(/\$([A-Z_][A-Z0-9_]*)/g, (_, name) => env[name] || "");
	}

	/** Tokenize a POSIX-like command line supporting quotes, escapes, and | pipes. */
	function parsePipeline(line, env) {
		const segments = [];
		let cur = [];
		let buf = "";
		let quote = "";
		let esc = false;
		const pushTok = () => {
			if (!buf) return;
			cur.push(quote === "'" ? buf : expandVars(buf, env));
			buf = "";
		};
		for (let i = 0; i < line.length; i += 1) {
			const ch = line[i];
			if (esc) {
				buf += ch;
				esc = false;
				continue;
			}
			if (ch === "\\" && quote !== "'") {
				esc = true;
				continue;
			}
			if (quote) {
				if (ch === quote) quote = "";
				else buf += ch;
				continue;
			}
			if (ch === "'" || ch === '"') {
				quote = ch;
				continue;
			}
			if (ch === "|") {
				pushTok();
				if (cur.length) segments.push(cur);
				cur = [];
				continue;
			}
			if (/\s/.test(ch)) {
				pushTok();
				continue;
			}
			buf += ch;
		}
		pushTok();
		if (cur.length) segments.push(cur);
		return segments;
	}

	/** Parse short combined flags (-la) and positional arguments. */
	function parseArgs(argv) {
		const flags = new Set();
		const pos = [];
		const kv = {};
		for (let i = 0; i < argv.length; i += 1) {
			const a = argv[i];
			if (a === "-n" || a === "-name" || a === "-type") {
				kv[a.slice(1)] = argv[i + 1] || "";
				i += 1;
			} else if (a.startsWith("-") && a.length > 1 && !a.startsWith("--")) {
				for (let j = 1; j < a.length; j += 1) flags.add(a[j]);
			} else if (a.startsWith("--")) {
				flags.add(a.slice(2));
			} else {
				pos.push(a);
			}
		}
		return { flags, pos, kv };
	}

	function complete(line, cwd, cmdNames) {
		const parts = line.split(/\s+/);
		const last = parts[parts.length - 1] || "";
		if (parts.length <= 1) {
			return cmdNames.filter((c) => c.startsWith(last)).sort();
		}
		const slash = last.lastIndexOf("/");
		const dirPart = slash >= 0 ? last.slice(0, slash + 1) : "";
		const stem = slash >= 0 ? last.slice(slash + 1) : last;
		const resolvedDir = VFS().normalize(cwd, dirPart || ".");
		const node = VFS().NODES[resolvedDir];
		if (!node || node.type !== "dir") return [];
		return VFS()
			.children(resolvedDir)
			.filter((n) => n.startsWith(stem))
			.map((n) => {
				const full = resolvedDir === "/" ? `/${n}` : `${resolvedDir}/${n}`;
				const isDir = VFS().NODES[full] && VFS().NODES[full].type === "dir";
				return `${dirPart}${n}${isDir ? "/" : ""}`;
			});
	}

	window.PolyPrologueShell = { parsePipeline, parseArgs, complete };
})();
