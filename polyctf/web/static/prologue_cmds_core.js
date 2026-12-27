(() => {
	"use strict";

	const VFS = () => window.PolyPrologueVFS;
	const SH = () => window.PolyPrologueShell;

	function fmtLong(name, node) {
		const sz = String(node.size || 0).padStart(6, " ");
		return `${node.mode} 1 ${node.uid.padEnd(7, " ")} ${node.gid.padEnd(7, " ")} ${sz} ${name}`;
	}

	function escapeGlobToRegex(glob) {
		const escaped = glob.replace(/[.+^${}()|[\]\\]/g, "\\$&");
		return new RegExp(`^${escaped.replace(/\*/g, ".*").replace(/\?/g, ".")}$`);
	}

	function readFile(arg, ctx) {
		const target = VFS().normalize(ctx.cwd, arg);
		if (!VFS().canTraverse(target, ctx)) {
			return { ok: false, text: "", err: `cat: ${arg}: Permissão negada` };
		}
		const node = VFS().NODES[target];
		if (!node) return { ok: false, text: "", err: `cat: ${arg}: Arquivo não encontrado` };
		if (node.type === "dir") return { ok: false, text: "", err: `cat: ${arg}: É um diretório` };
		if (!VFS().canAccess(node, "r", ctx)) return { ok: false, text: "", err: `cat: ${arg}: Permissão negada (mode ${node.mode}, grupo ${node.gid})` };
		if (node.type === "bin") return { ok: false, text: "", err: `cat: ${arg}: Arquivo binário ELF (use file, ldd ou strings)` };
		ctx.readFiles.add(target);
		return { ok: true, text: node.content || "", err: "" };
	}

	function cmdLs(argv, ctx) {
		const { flags, pos } = SH().parseArgs(argv);
		const showAll = flags.has("a");
		const longFmt = flags.has("l");
		const targets = pos.length ? pos : ["."];
		const blocks = [];
		let hadErr = false;

		targets.forEach((raw) => {
			const target = VFS().normalize(ctx.cwd, raw);
			const node = VFS().NODES[target];
			if (!VFS().canTraverse(target, ctx) || (node && !VFS().canAccess(node, "r", ctx))) { hadErr = true; blocks.push(`ls: não foi possível abrir '${raw}': Permissão negada`); return; }
			if (!node) { hadErr = true; blocks.push(`ls: '${raw}': Arquivo ou diretório não encontrado`); return; }
			if (node.type !== "dir") { blocks.push(longFmt ? fmtLong(raw, node) : raw); return; }
			const names = VFS()
				.children(target)
				.filter((n) => showAll || !n.startsWith("."));
			let body = "";
			if (!longFmt) {
				body = names.join("  ");
			} else {
				const rows = [];
				if (showAll) {
					rows.push(fmtLong(".", node));
					const parentPath = VFS().normalize(target, "..");
					rows.push(fmtLong("..", VFS().NODES[parentPath] || node));
				}
				names.forEach((n) => {
					const full = target === "/" ? `/${n}` : `${target}/${n}`;
					rows.push(fmtLong(n, VFS().NODES[full]));
				});
				body = rows.join("\n");
			}
			blocks.push(targets.length > 1 ? `${raw}:\n${body}` : body);
		});
		return { out: blocks.join("\n\n"), kind: hadErr ? "err" : "" };
	}

	function cmdCd(argv, ctx) {
		const dest = argv[0] === "-" ? ctx.oldCwd || "/home/recruta" : argv[0] || "~";
		const target = VFS().normalize(ctx.cwd, dest);
		const node = VFS().NODES[target];
		if (!VFS().canTraverse(target, ctx)) return { out: `cd: ${dest}: Permissão negada`, kind: "err" };
		if (!node) return { out: `cd: ${dest}: Diretório não encontrado`, kind: "err" };
		if (node.type !== "dir") return { out: `cd: ${dest}: Não é um diretório`, kind: "err" };
		if (!VFS().canAccess(node, "x", ctx)) return { out: `cd: ${dest}: Permissão negada`, kind: "err" };
		ctx.oldCwd = ctx.cwd;
		ctx.cwd = target;
		return { out: "" };
	}

	function cmdCat(argv, ctx, stdin) {
		if (!argv.length) return { out: stdin || "" };
		const out = [];
		let hadErr = false;
		argv.forEach((arg) => {
			if (arg === "-") { out.push(stdin || ""); return; }
			const r = readFile(arg, ctx);
			if (r.ok) out.push(r.text);
			else { hadErr = true; out.push(r.err); }
		});
		return { out: out.join("\n"), kind: hadErr ? "err" : "" };
	}

	function cmdHeadTail(argv, ctx, stdin, isTail) {
		const { kv, pos } = SH().parseArgs(argv);
		const n = Math.max(1, parseInt(kv.n || "10", 10) || 10);
		if (!pos.length) {
			if (!stdin) return { out: "" };
			const lines = stdin.split("\n");
			return { out: (isTail ? lines.slice(-n) : lines.slice(0, n)).join("\n") };
		}
		const blocks = [];
		let hadErr = false;
		pos.forEach((arg) => {
			const r = readFile(arg, ctx);
			if (!r.ok) { hadErr = true; blocks.push(r.err); return; }
			const lines = r.text.split("\n");
			const sliced = (isTail ? lines.slice(-n) : lines.slice(0, n)).join("\n");
			blocks.push(pos.length > 1 ? `==> ${arg} <==\n${sliced}` : sliced);
		});
		return { out: blocks.join("\n"), kind: hadErr ? "err" : "" };
	}

	function cmdGrep(argv, ctx, stdin) {
		const { flags, pos } = SH().parseArgs(argv);
		if (!pos.length) return { out: "Uso: grep [-i] [-n] [-v] [-r] <padrao> [arquivo...]", kind: "err" };
		const ci = flags.has("i"), showNum = flags.has("n"), inv = flags.has("v"), rec = flags.has("r") || flags.has("R");
		const pat = ci ? pos[0].toLowerCase() : pos[0];
		const targets = pos.slice(1);
		const matchLines = (text, prefix) =>
			text.split("\n").map((ln, idx) => ({ ln, idx: idx + 1 }))
				.filter(({ ln }) => { const hit = ci ? ln.toLowerCase().includes(pat) : ln.includes(pat); return inv ? !hit : hit; })
				.map(({ ln, idx }) => `${prefix}${showNum ? `${idx}:` : ""}${ln}`);
		if (!targets.length) return { out: stdin ? matchLines(stdin, "").join("\n") : "" };
		const acc = [];
		let hadErr = false;
		targets.forEach((raw) => {
			const norm = VFS().normalize(ctx.cwd, raw);
			const node = VFS().NODES[norm];
			if (rec && node && node.type === "dir") {
				if (!VFS().canAccess(node, "r", ctx)) { hadErr = true; acc.push(`grep: ${raw}: Permissão negada`); return; }
				VFS().walk(norm).forEach((p) => {
					const n = VFS().NODES[p];
					if (n.type !== "file" || !VFS().canTraverse(p, ctx) || !VFS().canAccess(n, "r", ctx)) return;
					const r = readFile(p, ctx);
					if (r.ok) acc.push(...matchLines(r.text, `${p}:`));
				});
				return;
			}
			const r = readFile(raw, ctx);
			if (!r.ok) { hadErr = true; acc.push(r.err.replace(/^cat:/, "grep:")); return; }
			acc.push(...matchLines(r.text, targets.length > 1 ? `${raw}:` : ""));
		});
		return { out: acc.join("\n"), kind: hadErr ? "err" : "" };
	}

	function cmdWc(argv, ctx, stdin) {
		const { flags, pos } = SH().parseArgs(argv);
		const wantAll = !flags.has("l") && !flags.has("w") && !flags.has("c");
		const count = (t) => ({ l: t ? t.split("\n").length : 0, w: t.trim() ? t.trim().split(/\s+/).length : 0, c: t.length });
		const fmt = (c, label) => {
			const cols = [];
			if (wantAll || flags.has("l")) cols.push(String(c.l).padStart(4, " "));
			if (wantAll || flags.has("w")) cols.push(String(c.w).padStart(4, " "));
			if (wantAll || flags.has("c")) cols.push(String(c.c).padStart(5, " "));
			return label ? `${cols.join(" ")} ${label}` : cols.join(" ").trim();
		};
		if (!pos.length) return { out: fmt(count(stdin || ""), "") };
		const out = [];
		const tot = { l: 0, w: 0, c: 0 };
		let hadErr = false;
		pos.forEach((arg) => {
			const r = readFile(arg, ctx);
			if (!r.ok) { hadErr = true; out.push(r.err.replace(/^cat:/, "wc:")); return; }
			const c = count(r.text);
			tot.l += c.l; tot.w += c.w; tot.c += c.c;
			out.push(fmt(c, arg));
		});
		if (pos.length > 1) out.push(fmt(tot, "total"));
		return { out: out.join("\n"), kind: hadErr ? "err" : "" };
	}

	function cmdFind(argv, ctx) {
		const { kv, pos } = SH().parseArgs(argv);
		const raw = pos[0] || ".";
		const root = VFS().normalize(ctx.cwd, raw);
		if (!VFS().NODES[root]) return { out: `find: '${raw}': Caminho não encontrado`, kind: "err" };
		if (root.startsWith("/srv/ledger") && ctx.inspected) ctx.inspected.add("ledger");
		const pat = kv.name ? escapeGlobToRegex(kv.name) : null;
		const wantedType = kv.type || "";
		const hits = VFS().walk(root).filter((p) => {
			if (!VFS().canTraverse(p, ctx)) return false;
			const node = VFS().NODES[p];
			const base = p.split("/").pop() || "/";
			if (pat && !pat.test(base)) return false;
			if (wantedType === "f" && node.type === "dir") return false;
			if (wantedType === "d" && node.type !== "dir") return false;
			return true;
		});
		return { out: hits.join("\n") };
	}

	function cmdFile(argv, ctx) {
		if (!argv.length) return { out: "Uso: file <caminho>", kind: "err" };
		const target = VFS().normalize(ctx.cwd, argv[0]);
		const node = VFS().NODES[target];
		if (!node) return { out: `${argv[0]}: não encontrado`, kind: "err" };
		if (node.type === "dir") return { out: `${target}: directory` };
		if (node.type === "bin") return { out: `${target}: ELF 64-bit LSB pie executable, x86-64, dynamically linked` };
		return { out: `${target}: ASCII text (${node.mode})` };
	}

	function cmdStat(argv, ctx) {
		if (!argv.length) return { out: "Uso: stat <caminho>", kind: "err" };
		const target = VFS().normalize(ctx.cwd, argv[0]);
		const node = VFS().NODES[target];
		if (!node) return { out: `stat: '${argv[0]}': não encontrado`, kind: "err" };
		if (target.startsWith("/srv/ledger") && ctx.inspected) ctx.inspected.add("ledger");
		return { out: `Arquivo: ${target}\nTipo: ${node.type}  Tamanho: ${node.size} bytes\nAcesso: ${node.mode}  Uid: ${node.uid}  Gid: ${node.gid}` };
	}

	function cmdStrings(argv, ctx) {
		if (!argv.length) return { out: "Uso: strings <binario>", kind: "err" };
		const target = VFS().normalize(ctx.cwd, argv[0]);
		const node = VFS().NODES[target];
		if (!node) return { out: `strings: '${argv[0]}': não encontrado`, kind: "err" };
		if (node.type === "dir") return { out: `strings: '${argv[0]}': É um diretório`, kind: "err" };
		if (!VFS().canTraverse(target, ctx) || !VFS().canAccess(node, "r", ctx)) return { out: `strings: '${argv[0]}': Permissão negada`, kind: "err" };
		if (target.startsWith("/srv/ledger") && ctx.inspected) ctx.inspected.add("ledger");
		return { out: node.strings ? node.strings.join("\n") : node.content || "" };
	}

	window.PolyPrologueCmdsCore = {
		pwd: (_a, ctx) => ({ out: ctx.cwd }),
		ls: cmdLs, cd: cmdCd, cat: cmdCat,
		head: (a, ctx, s) => cmdHeadTail(a, ctx, s, false),
		tail: (a, ctx, s) => cmdHeadTail(a, ctx, s, true),
		grep: cmdGrep, wc: cmdWc, find: cmdFind,
		file: cmdFile, stat: cmdStat, strings: cmdStrings,
		echo: (a) => ({ out: a.join(" ") }),
		env: (_a, ctx) => {
			const e = Object.assign(window.PolyPrologueFSM.buildEnv(ctx), { USER: (ctx && ctx.user) || "recruta" });
			return { out: Object.entries(e).map(([k, v]) => `${k}=${v}`).join("\n") };
		},
	};
})();
