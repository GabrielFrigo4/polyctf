(() => {
	"use strict";

	const VFS = () => window.PolyPrologueVFS;

	function longestCommonPrefix(list) {
		if (!list.length) return "";
		let prefix = list[0];
		for (let i = 1; i < list.length; i += 1) {
			while (!list[i].startsWith(prefix) && prefix.length > 0) {
				prefix = prefix.slice(0, -1);
			}
		}
		return prefix;
	}

	/** Tokenize a POSIX-like command line supporting quotes, escapes, $VAR, and | pipes. */
	function parsePipeline(line, env) {
		const segments = [];
		let cur = [];
		let buf = "";
		let hadToken = false;
		let quote = "";
		let esc = false;
		let sawPipe = false;

		const pushTok = () => {
			if (!hadToken) return;
			cur.push(buf);
			buf = "";
			hadToken = false;
		};

		const readVar = (src, pos) => {
			if (src[pos] !== "$") return null;
			const rest = src.slice(pos + 1);
			const m = rest.match(/^([A-Z_][A-Z0-9_]*)/);
			if (!m) return null;
			return { value: env[m[1]] !== undefined ? env[m[1]] : "", consumed: m[1].length + 1 };
		};

		for (let i = 0; i < line.length; i += 1) {
			const ch = line[i];
			if (esc) {
				buf += ch;
				hadToken = true;
				esc = false;
				continue;
			}
			if (ch === "\\" && quote !== "'") {
				esc = true;
				hadToken = true;
				continue;
			}
			if (quote) {
				if (ch === quote) {
					quote = "";
				} else if (quote === '"' && ch === "$") {
					const v = readVar(line, i);
					if (v) {
						buf += v.value;
						i += v.consumed - 1;
					} else {
						buf += ch;
					}
				} else {
					buf += ch;
				}
				hadToken = true;
				continue;
			}
			if (ch === "'" || ch === '"') {
				quote = ch;
				hadToken = true;
				continue;
			}
			if (ch === ">" || ch === "<") {
				return {
					segments: [],
					error: "sh: redirecionamento de I/O desabilitado neste laboratório read-only (use pipes '|').",
				};
			}
			if (ch === "|") {
				pushTok();
				if (!cur.length) {
					return { segments: [], error: "sh: erro de sintaxe próximo a '|'" };
				}
				segments.push(cur);
				cur = [];
				sawPipe = true;
				continue;
			}
			if (/\s/.test(ch)) {
				pushTok();
				continue;
			}
			if (ch === "$") {
				const v = readVar(line, i);
				if (v) {
					buf += v.value;
					hadToken = true;
					i += v.consumed - 1;
					continue;
				}
			}
			buf += ch;
			hadToken = true;
			sawPipe = false;
		}
		if (quote) {
			return { segments: [], error: "sh: erro de sintaxe: aspa não fechada" };
		}
		if (esc) {
			return { segments: [], error: "sh: erro de sintaxe: escape incompleto" };
		}
		pushTok();
		if (sawPipe && !cur.length) {
			return { segments: [], error: "sh: erro de sintaxe: pipe incompleto" };
		}
		if (cur.length) segments.push(cur);
		return { segments, error: "" };
	}

	/** Parse short combined flags (-la), -n/-name/-type, -<num>, and positional arguments. */
	function parseArgs(argv) {
		const flags = new Set();
		const pos = [];
		const kv = {};
		for (let i = 0; i < argv.length; i += 1) {
			const a = argv[i];
			if (a === "-n" || a === "-name" || a === "-type") {
				kv[a.slice(1)] = argv[i + 1] || "";
				i += 1;
			} else if (/^-n\d+$/.test(a)) {
				kv.n = a.slice(2);
			} else if (/^-\d+$/.test(a)) {
				kv.n = a.slice(1);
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

	function complete(line, cwd, cmdNames, cursorPos, ctx) {
		const pos = typeof cursorPos === "number" ? cursorPos : line.length;
		const left = line.slice(0, pos);
		const pipeIdx = left.lastIndexOf("|");
		const segStart = pipeIdx >= 0 ? pipeIdx + 1 : 0;
		const seg = left.slice(segStart);
		const leadingWs = seg.match(/^\s*/)[0].length;
		const trimmed = seg.slice(leadingWs);
		const tokMatch = seg.match(/([^\s]*)$/);
		const last = tokMatch ? tokMatch[1] : "";
		const start = pos - last.length;
		const isCmd = !/\s/.test(trimmed);

		if (isCmd) {
			const matches = cmdNames.filter((c) => c.startsWith(last)).sort();
			return {
				matches,
				start,
				end: pos,
				lcp: longestCommonPrefix(matches),
				appendSpace: matches.length === 1,
			};
		}

		const slash = last.lastIndexOf("/");
		const dirPart = slash >= 0 ? last.slice(0, slash + 1) : "";
		const stem = slash >= 0 ? last.slice(slash + 1) : last;
		const resolvedDir = VFS().normalize(cwd, dirPart || ".");
		const node = VFS().NODES[resolvedDir];
		if (!node || node.type !== "dir" || !VFS().canTraverse(resolvedDir, ctx) || !VFS().canAccess(node, "r", ctx)) {
			return { matches: [], start, end: pos, lcp: "", appendSpace: false };
		}
		const matches = VFS()
			.children(resolvedDir)
			.filter((n) => n.startsWith(stem))
			.map((n) => {
				const full = resolvedDir === "/" ? `/${n}` : `${resolvedDir}/${n}`;
				const isDir = VFS().NODES[full] && VFS().NODES[full].type === "dir";
				return `${dirPart}${n}${isDir ? "/" : ""}`;
			});
		const single = matches.length === 1;
		return {
			matches,
			start,
			end: pos,
			lcp: longestCommonPrefix(matches),
			appendSpace: single && !matches[0].endsWith("/"),
		};
	}

	window.PolyPrologueShell = { parsePipeline, parseArgs, complete };
})();
