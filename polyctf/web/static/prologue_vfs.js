(() => {
	"use strict";

	const FLAG = "FIELD{conheca_o_terreno_e_o_alvo}";
	const CURRENT_USER = "recruta";
	const CURRENT_GROUP = "recruta";

	const NODES = {
		"/": { type: "dir", mode: "drwxr-xr-x", uid: "root", gid: "root", size: 4096 },
		"/home": { type: "dir", mode: "drwxr-xr-x", uid: "root", gid: "root", size: 4096 },
		"/home/recruta": {
			type: "dir",
			mode: "drwxr-xr-x",
			uid: "recruta",
			gid: "recruta",
			size: 4096,
		},
		"/home/recruta/briefing.txt": {
			type: "file",
			mode: "-rw-r--r--",
			uid: "recruta",
			gid: "recruta",
			size: 268,
			content: [
				"JORNADA 0: CONHECA O TERRENO",
				"Objetivo: auditar o servico local ledger-agent sem acesso privilegiado.",
				"1. Liste processos (ps aux) e portas abertas (ss ou netstat).",
				"2. Inspecione /srv/ledger e suas permissoes (ls -la, cat, stat).",
				"3. Encontre a flag FIELD{...} usando busca (find / grep -r) e envie com: submit <flag>",
			].join("\n"),
		},
		"/home/recruta/.profile": {
			type: "file",
			mode: "-rw-r--r--",
			uid: "recruta",
			gid: "recruta",
			size: 74,
			content:
				"export USER=recruta\nexport HOME=/home/recruta\nexport PATH=/usr/bin:/bin",
		},
		"/srv": { type: "dir", mode: "drwxr-xr-x", uid: "root", gid: "root", size: 4096 },
		"/srv/ledger": {
			type: "dir",
			mode: "drwxr-xr-x",
			uid: "ledger",
			gid: "audit",
			size: 4096,
		},
		"/srv/ledger/ledger.conf": {
			type: "file",
			mode: "-rw-r--r--",
			uid: "ledger",
			gid: "audit",
			size: 214,
			content: [
				"service=ledger-agent",
				"listen=127.0.0.1:9412",
				"user=ledger",
				"group=audit",
				"secret_path=/srv/ledger/secret/token",
				"handoff_dir=/srv/ledger/pub",
			].join("\n"),
		},
		"/srv/ledger/bin": {
			type: "dir",
			mode: "drwxr-xr-x",
			uid: "root",
			gid: "root",
			size: 4096,
		},
		"/srv/ledger/bin/ledger-agent": {
			type: "bin",
			mode: "-rwxr-xr-x",
			uid: "ledger",
			gid: "audit",
			size: 48200,
			ldd: "libc.so.6 => /lib/x86_64-linux-gnu/libc.so.6\nlibsqlite3.so.0 => /usr/lib/libsqlite3.so.0",
			strings: [
				"ledger-agent v0.3",
				"openat(/srv/ledger/secret/token) -> EACCES se fora do grupo audit",
				"fallback_export=/srv/ledger/pub/handoff.txt",
			],
		},
		"/srv/ledger/secret": {
			type: "dir",
			mode: "drwxr-x---",
			uid: "ledger",
			gid: "audit",
			size: 4096,
		},
		"/srv/ledger/secret/token": {
			type: "file",
			mode: "-rw-r-----",
			uid: "ledger",
			gid: "audit",
			size: 64,
			content: "",
		},
		"/srv/ledger/pub": {
			type: "dir",
			mode: "drwxr-xr-x",
			uid: "ledger",
			gid: "audit",
			size: 4096,
		},
		"/srv/ledger/pub/handoff.txt": {
			type: "file",
			mode: "-rw-r--r--",
			uid: "ledger",
			gid: "audit",
			size: 188,
			content: [
				"# Relatorio de auditoria exportado pelo ledger-agent",
				"diagnostico=permissao_0640_grupo_audit_ok",
				"nota=exportacao_publica_deve_ser_restrita",
				`flag=${FLAG}`,
			].join("\n"),
		},
		"/etc": { type: "dir", mode: "drwxr-xr-x", uid: "root", gid: "root", size: 4096 },
		"/etc/os-release": {
			type: "file",
			mode: "-rw-r--r--",
			uid: "root",
			gid: "root",
			size: 98,
			content:
				'NAME="PolyCTF Sandbox Linux"\nID=polyctf\nPRETTY_NAME="PolyCTF Campo Base"',
		},
	};

	const PROCS = {
		1: { user: "root", cmd: "/sbin/init", trace: "init: gerenciando servicos locais." },
		412: {
			user: "ledger",
			cmd: "/srv/ledger/bin/ledger-agent --conf /srv/ledger/ledger.conf",
			trace: [
				"pid=412 uid=ledger gid=audit",
				"openat('/srv/ledger/secret/token', O_RDONLY) = 4 (ok como grupo audit)",
				"openat('/srv/ledger/pub/handoff.txt', O_WRONLY) = 5 (mode 0644 -> legivel por todos!)",
			].join("\n"),
		},
		530: {
			user: "recruta",
			cmd: "-sh",
			trace: "pid=530 uid=recruta gid=recruta (shell interativo read-only)",
		},
	};

	function activeUser(ctxOrUser) {
		if (!ctxOrUser) return CURRENT_USER;
		return typeof ctxOrUser === "string" ? ctxOrUser : ctxOrUser.user || CURRENT_USER;
	}

	function canAccess(node, bit, ctxOrUser) {
		if (!node || !node.mode || node.mode.length < 10) return false;
		const user = activeUser(ctxOrUser);
		if (user === "root") return true;
		const idxMap = { r: 0, w: 1, x: 2 };
		const offset = idxMap[bit];
		if (offset === undefined) return false;
		let start = 7;
		if (node.uid === user) start = 1;
		else if (node.gid === CURRENT_GROUP) start = 4;
		return node.mode[start + offset] === bit;
	}

	function normalize(cwd, raw) {
		if (!raw || raw === ".") return cwd;
		let path =
			raw === "~"
				? "/home/recruta"
				: raw.startsWith("~/")
					? `/home/recruta/${raw.slice(2)}`
					: raw;
		if (!path.startsWith("/")) path = `${cwd === "/" ? "" : cwd}/${path}`;
		const out = [];
		path.split("/").forEach((part) => {
			if (!part || part === ".") return;
			if (part === "..") out.pop();
			else out.push(part);
		});
		return `/${out.join("/")}`;
	}

	function canTraverse(path, ctxOrUser) {
		if (activeUser(ctxOrUser) === "root") return true;
		if (path === "/") return canAccess(NODES["/"], "x", ctxOrUser);
		const parts = path.split("/").filter(Boolean);
		let cur = "";
		for (let i = 0; i < parts.length - 1; i += 1) {
			cur += `/${parts[i]}`;
			if (!NODES[cur] || NODES[cur].type !== "dir" || !canAccess(NODES[cur], "x", ctxOrUser)) {
				return false;
			}
		}
		return true;
	}

	function children(dirPath) {
		const prefix = dirPath === "/" ? "/" : `${dirPath}/`;
		const names = [];
		Object.keys(NODES).forEach((k) => {
			if (k === dirPath || !k.startsWith(prefix)) return;
			const rest = k.slice(prefix.length);
			if (!rest.includes("/")) names.push(rest);
		});
		return names.sort();
	}

	function walk(rootPath) {
		const prefix = rootPath === "/" ? "/" : `${rootPath}/`;
		return Object.keys(NODES)
			.filter((k) => k === rootPath || k.startsWith(prefix))
			.sort();
	}

	window.PolyPrologueVFS = {
		FLAG,
		NODES,
		PROCS,
		canAccess,
		canTraverse,
		normalize,
		children,
		walk,
	};
})();
