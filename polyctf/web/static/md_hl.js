(() => {
	"use strict";

	const BASE_KW = new Set([
		"if", "else", "elif", "fi", "then", "for", "while", "do", "done", "case", "esac", "in",
		"switch", "break", "continue", "return", "function", "fn", "func", "def", "sub", "end",
		"class", "struct", "enum", "type", "interface", "trait", "impl", "const", "let", "var",
		"local", "export", "import", "from", "use", "require", "include", "package", "module",
		"pub", "public", "private", "protected", "static", "async", "await", "try", "catch",
		"except", "finally", "raise", "throw", "new", "true", "false", "null", "nil", "none",
		"None", "True", "False", "and", "or", "not", "self", "this", "super", "match", "mut",
		"BEGIN", "END", "SELECT", "FROM", "WHERE", "INSERT", "INTO", "VALUES", "UPDATE", "SET",
		"DELETE", "JOIN", "ON", "AS", "GROUP", "BY", "ORDER", "LIMIT", "CREATE", "TABLE", "DROP",
		"ALTER", "UNION", "AND", "OR", "NOT", "NULL", "RUN", "CMD", "COPY", "ADD", "ENV", "ARG",
		"WORKDIR", "EXPOSE", "ENTRYPOINT", "LABEL", "USER", "server", "location", "proxy_pass",
		"reverse_proxy", "handle", "tls", "header", "root", "listen", "file_server", "log",
		"echo", "printf", "exit", "eval", "source", "param", "foreach",
	]);

	const LANG_ALIASES = {
		py: "python", python3: "python",
		sh: "shell", bash: "shell", zsh: "shell", posix: "shell", console: "shell",
		ps: "powershell", ps1: "powershell", pwsh: "powershell",
		js: "js", javascript: "js", mjs: "js", ts: "ts", typescript: "ts",
		rb: "ruby", pl: "perl", rs: "rust", golang: "go",
		c: "c", h: "c", cpp: "cpp", cxx: "cpp", cc: "cpp",
		yml: "yaml", docker: "dockerfile", caddy: "caddyfile", conf: "nginx",
	};

	const HASH_CMT = new Set([
		"python", "shell", "powershell", "ruby", "perl", "lua", "toml", "yaml",
		"nginx", "caddyfile", "dockerfile",
	]);
	const SLASH_CMT = new Set(["go", "rust", "c", "cpp", "js", "ts", "php", "json"]);
	const DASH_CMT = new Set(["sql", "lua"]);

	function normLang(lang) {
		const k = String(lang || "").trim().toLowerCase();
		return LANG_ALIASES[k] || k;
	}

	function pushTok(frag, cls, text) {
		if (!text) return;
		if (!cls) {
			frag.appendChild(document.createTextNode(text));
			return;
		}
		const span = document.createElement("span");
		span.className = `tok-${cls}`;
		span.textContent = text;
		frag.appendChild(span);
	}

	function isIdentStart(ch) {
		return /[A-Za-z_]/.test(ch);
	}

	function isIdent(ch) {
		return /[A-Za-z0-9_-]/.test(ch);
	}

	function highlight(code, lang) {
		const frag = document.createDocumentFragment();
		const src = String(code || "");
		const l = normLang(lang);
		const allowHash = HASH_CMT.has(l) || !l;
		const allowSlash = SLASH_CMT.has(l) || !l;
		const allowDash = DASH_CMT.has(l);
		let i = 0;
		const n = src.length;

		while (i < n) {
			const ch = src[i];
			const next = src[i + 1] || "";

			if (allowSlash && ch === "/" && next === "/") {
				const end = src.indexOf("\n", i);
				const j = end === -1 ? n : end;
				pushTok(frag, "cmt", src.slice(i, j));
				i = j;
				continue;
			}
			if (allowSlash && ch === "/" && next === "*") {
				const end = src.indexOf("*/", i + 2);
				const j = end === -1 ? n : end + 2;
				pushTok(frag, "cmt", src.slice(i, j));
				i = j;
				continue;
			}
			if (allowDash && ch === "-" && next === "-") {
				const end = src.indexOf("\n", i);
				const j = end === -1 ? n : end;
				pushTok(frag, "cmt", src.slice(i, j));
				i = j;
				continue;
			}
			if (allowHash && ch === "#") {
				const end = src.indexOf("\n", i);
				const j = end === -1 ? n : end;
				pushTok(frag, "cmt", src.slice(i, j));
				i = j;
				continue;
			}
			if (ch === '"' || ch === "'" || ch === "`") {
				const q = ch;
				let j = i + 1;
				while (j < n) {
					if (src[j] === "\\") {
						j += 2;
						continue;
					}
					if (src[j] === q) {
						j += 1;
						break;
					}
					if (q !== "`" && src[j] === "\n") break;
					j += 1;
				}
				pushTok(frag, "str", src.slice(i, j));
				i = j;
				continue;
			}
			if (ch === "$" && /[A-Za-z_{]/.test(next)) {
				let j = i + 1;
				if (src[j] === "{") {
					const close = src.indexOf("}", j + 1);
					j = close === -1 ? n : close + 1;
				} else {
					while (j < n && /[A-Za-z0-9_]/.test(src[j])) j += 1;
				}
				pushTok(frag, "var", src.slice(i, j));
				i = j;
				continue;
			}
			if (/[0-9]/.test(ch) && (i === 0 || !/[A-Za-z0-9_]/.test(src[i - 1]))) {
				let j = i + 1;
				while (j < n && /[0-9a-fA-FxXoObB._]/.test(src[j])) j += 1;
				pushTok(frag, "num", src.slice(i, j));
				i = j;
				continue;
			}
			if (isIdentStart(ch)) {
				let j = i + 1;
				while (j < n && (isIdent(src[j]) && (src[j] !== "-" || l === "yaml" || l === "toml" || l === "nginx" || l === "caddyfile"))) {
					j += 1;
				}
				const word = src.slice(i, j);
				const upper = word.toUpperCase();
				if (BASE_KW.has(word) || (l === "sql" && BASE_KW.has(upper)) || (l === "dockerfile" && BASE_KW.has(upper))) {
					pushTok(frag, "kw", word);
				} else if (src[j] === "(") {
					pushTok(frag, "fn", word);
				} else if ((l === "yaml" || l === "toml" || l === "json") && src[j] === ":") {
					pushTok(frag, "var", word);
				} else {
					pushTok(frag, "", word);
				}
				i = j;
				continue;
			}
			if (/[=<>!+\-*/%&|^~:]/.test(ch)) {
				pushTok(frag, "op", ch);
				i += 1;
				continue;
			}
			pushTok(frag, "", ch);
			i += 1;
		}
		return frag;
	}

	window.PolyHL = { highlight, normLang };
})();
