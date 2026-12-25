(() => {
	"use strict";

	const VFS = () => window.PolyPrologueVFS;
	const SH = () => window.PolyPrologueShell;

	function fmtLong(name, node) {
		const sz = String(node.size || 0).padStart(6, " ");
		return `${node.mode} 1 ${node.uid.padEnd(7, " ")} ${node.gid.padEnd(7, " ")} ${sz} ${name}`;
	}

	function cmdLs(argv, ctx) {
		const { flags, pos } = SH().parseArgs(argv);
		const showAll = flags.has("a");
		const longFmt = flags.has("l");
		const target = VFS().normalize(ctx.cwd, pos[0] || ".");
		const node = VFS().NODES[target];
		if (!node) return { out: `ls: '${pos[0]}': Arquivo ou diretório não encontrado` };
		if (node.type !== "dir") {
			return { out: longFmt ? fmtLong(pos[0] || target, node) : pos[0] || target };
		}
		const names = VFS()
			.children(target)
			.filter((n) => showAll || !n.startsWith("."));
		if (!longFmt) return { out: names.join("  ") };
		const rows = [];
		if (showAll) rows.push(fmtLong(".", node));
		names.forEach((n) => {
			const full = target === "/" ? `/${n}` : `${target}/${n}`;
			rows.push(fmtLong(n, VFS().NODES[full]));
		});
		return { out: rows.join("\n") };
	}

	function cmdCd(argv, ctx) {
		const dest = argv[0] === "-" ? ctx.oldCwd || "/home/recruta" : argv[0] || "~";
		const target = VFS().normalize(ctx.cwd, dest);
		const node = VFS().NODES[target];
		if (!node) return { out: `cd: ${dest}: Diretório não encontrado` };
		if (node.type !== "dir") return { out: `cd: ${dest}: Não é um diretório` };
		ctx.oldCwd = ctx.cwd;
		ctx.cwd = target;
		return { out: "" };
	}

	function cmdCat(argv, ctx, stdin) {
		if (!argv.length) return { out: stdin || "" };
		const out = [];
		argv.forEach((arg) => {
			const target = VFS().normalize(ctx.cwd, arg);
			const node = VFS().NODES[target];
			if (!node) out.push(`cat: ${arg}: Arquivo não encontrado`);
			else if (node.type === "dir") out.push(`cat: ${arg}: É um diretório`);
			else if (node.denied)
				out.push(
					`cat: ${arg}: Permissão negada (mode ${node.mode}, grupo ${node.gid})`,
				);
			else if (node.type === "bin")
				out.push(`cat: ${arg}: Arquivo binário ELF (use file, ldd ou strings)`);
			else {
				ctx.readFiles.add(target);
				out.push(node.content || "");
			}
		});
		return { out: out.join("\n") };
	}

	function cmdHeadTail(argv, ctx, stdin, isTail) {
		const { kv, pos } = SH().parseArgs(argv);
		const n = Math.max(1, parseInt(kv.n || "10", 10) || 10);
		const raw = pos.length ? cmdCat([pos[0]], ctx, "").out : stdin || "";
		const lines = raw.split("\n");
		const sliced = isTail ? lines.slice(-n) : lines.slice(0, n);
		return { out: sliced.join("\n") };
	}

	function cmdGrep(argv, ctx, stdin) {
		const { flags, pos } = SH().parseArgs(argv);
		if (!pos.length) return { out: "Uso: grep [-i] [-n] <padrao> [arquivo]" };
		const pat = flags.has("i") ? pos[0].toLowerCase() : pos[0];
		const files = pos.slice(1);
		const matchLines = (text, prefix) =>
			text
				.split("\n")
				.map((ln, idx) => ({ ln, idx: idx + 1 }))
				.filter(({ ln }) =>
					flags.has("i") ? ln.toLowerCase().includes(pat) : ln.includes(pat),
				)
				.map(({ ln, idx }) => `${prefix}${flags.has("n") ? `${idx}:` : ""}${ln}`);
		if (!files.length) return { out: matchLines(stdin || "", "").join("\n") };
		const acc = [];
		files.forEach((f) => {
			const res = cmdCat([f], ctx, "").out;
			acc.push(...matchLines(res, files.length > 1 ? `${f}:` : ""));
		});
		return { out: acc.join("\n") };
	}

	function cmdFind(argv, ctx) {
		const { kv, pos } = SH().parseArgs(argv);
		const root = VFS().normalize(ctx.cwd, pos[0] || ".");
		if (!VFS().NODES[root]) return { out: `find: '${pos[0]}': Caminho não encontrado` };
		const pat = kv.name
			? new RegExp(`^${kv.name.replace(/\./g, "\\.").replace(/\*/g, ".*")}$`)
			: null;
		const wantedType = kv.type || "";
		const hits = VFS()
			.walk(root)
			.filter((p) => {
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
		if (!argv.length) return { out: "Uso: file <caminho>" };
		const target = VFS().normalize(ctx.cwd, argv[0]);
		const node = VFS().NODES[target];
		if (!node) return { out: `${argv[0]}: não encontrado` };
		if (node.type === "dir") return { out: `${target}: directory` };
		if (node.type === "bin")
			return {
				out: `${target}: ELF 64-bit LSB pie executable, x86-64, dynamically linked`,
			};
		return { out: `${target}: ASCII text (${node.mode})` };
	}

	function cmdStat(argv, ctx) {
		if (!argv.length) return { out: "Uso: stat <caminho>" };
		const target = VFS().normalize(ctx.cwd, argv[0]);
		const node = VFS().NODES[target];
		if (!node) return { out: `stat: '${argv[0]}': não encontrado` };
		return {
			out: `Arquivo: ${target}\nTipo: ${node.type}  Tamanho: ${node.size} bytes\nAcesso: ${node.mode}  Uid: ${node.uid}  Gid: ${node.gid}`,
		};
	}

	function cmdStrings(argv, ctx) {
		if (!argv.length) return { out: "Uso: strings <binario>" };
		const target = VFS().normalize(ctx.cwd, argv[0]);
		const node = VFS().NODES[target];
		if (!node) return { out: `strings: '${argv[0]}': não encontrado` };
		if (node.strings) return { out: node.strings.join("\n") };
		if (node.denied) return { out: `strings: '${argv[0]}': Permissão negada` };
		return { out: node.content || "" };
	}

	window.PolyPrologueCmdsCore = {
		pwd: (_a, ctx) => ({ out: ctx.cwd }),
		ls: cmdLs,
		cd: cmdCd,
		cat: cmdCat,
		head: (a, ctx, s) => cmdHeadTail(a, ctx, s, false),
		tail: (a, ctx, s) => cmdHeadTail(a, ctx, s, true),
		grep: cmdGrep,
		find: cmdFind,
		file: cmdFile,
		stat: cmdStat,
		strings: cmdStrings,
		echo: (a) => ({ out: a.join(" ") }),
		env: (_a, ctx) => ({
			out: `USER=recruta\nHOME=/home/recruta\nPWD=${ctx.cwd}\nSHELL=/bin/sh\nPATH=/usr/bin:/bin`,
		}),
	};
})();
