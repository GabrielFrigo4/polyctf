(() => {
	"use strict";

	const { el, box, button } = window.PolyAPI;
	const { navigate } = window.PolyRouter;

	function prettyCwd(cwd) {
		if (!cwd || cwd === "/home/recruta") return "~";
		if (cwd.startsWith("/home/recruta/")) return `~/${cwd.slice(14)}`;
		return cwd;
	}

	function fillPrompt(node, ctx) {
		const user = ctx.user || "recruta";
		const isRoot = user === "root";
		const cwd = prettyCwd(ctx.cwd);
		node.replaceChildren(
			el("span", { class: `tp-user${isRoot ? " is-root" : ""}` }, user),
			el("span", { class: "tp-at" }, "@"),
			el("span", { class: "tp-host" }, "polyctf"),
			el("span", { class: "tp-sep" }, ":"),
			el("span", { class: "tp-cwd" }, cwd),
			el("span", { class: `tp-sig${isRoot ? " is-root" : ""}` }, isRoot ? " # " : " $ "),
		);
		return `${user}@polyctf:${cwd}${isRoot ? " #" : " $"}`;
	}

	function render(container) {
		const fsm = window.PolyPrologueFSM;
		const data = window.PolyPrologueData;
		const ctx = fsm.createState();
		ctx.user = "recruta";
		ctx.ended = false;
		let histPos = ctx.history.length;
		let draft = "";

		const screen = el("div", { class: "term-screen", role: "log", "aria-live": "polite", "aria-label": "Terminal de Campo · Jornada 0" });
		const promptEl = el("span", { class: "term-prompt" });
		const titleEl = el("span", { class: "term-title" }, "recruta@polyctf:~ · sh");
		const input = el("input", { type: "text", class: "term-input", autocomplete: "off", spellcheck: "false", "aria-label": "Linha de comando do Terminal de Campo" });
		const mirrorBefore = el("span", { class: "term-mirror-text" });
		const blockCursor = el("span", { class: "term-block-cursor", "aria-hidden": "true" }, " ");
		const mirrorAfter = el("span", { class: "term-mirror-text" });
		const mirror = box("span", { class: "term-mirror", "aria-hidden": "true" }, mirrorBefore, blockCursor, mirrorAfter);
		const inputWrap = box("div", { class: "term-input-wrap" }, mirror, input);
		const activeLine = box("div", { class: "term-active-line" }, promptEl, inputWrap);
		screen.append(activeLine);

		const syncCursor = () => {
			const val = input.value;
			const pos = typeof input.selectionStart === "number" ? input.selectionStart : val.length;
			mirrorBefore.textContent = val.slice(0, pos);
			blockCursor.textContent = val[pos] || " ";
			mirrorAfter.textContent = val.slice(pos + 1);
		};

		let typingTimer = 0;
		const markTyping = () => {
			blockCursor.classList.add("is-typing");
			clearTimeout(typingTimer);
			typingTimer = setTimeout(() => blockCursor.classList.remove("is-typing"), 500);
		};

		const checklist = el("ul", { class: "pr-missions" });
		const completeCard = box(
			"div", { class: "pr-complete-card", hidden: true },
			el("strong", null, "✔ Jornada 0 concluída"),
			el("p", { class: "muted" }, "Você dominou reconhecimento, permissões e busca."),
			button("Ir para Trilhas", "btn-primary", () => navigate("#select")),
		);

		const appendOut = (text, cls) => {
			if (!text) return;
			screen.insertBefore(el("pre", { class: `term-line ${cls || ""}`.trim() }, text), activeLine);
			screen.scrollTop = screen.scrollHeight;
		};

		const clearScreen = () => {
			screen.querySelectorAll(".term-line").forEach((n) => n.remove());
			screen.scrollTop = 0;
		};

		const syncUI = () => {
			const p = fillPrompt(promptEl, ctx);
			titleEl.textContent = `${p.replace(/\s[$#]$/, "")} · sh`;
			input.disabled = Boolean(ctx.ended);
			activeLine.hidden = Boolean(ctx.ended);
			checklist.replaceChildren(...data.MISSIONS.map((m) => {
				const done = m.check(ctx);
				return box("li", { class: done ? "pr-m is-done" : "pr-m" }, el("strong", null, `${done ? "✔ " : "○ "}${m.title}`), el("small", { class: "muted" }, m.hint));
			}));
			completeCard.hidden = !ctx.solved;
			syncCursor();
		};

		const exec = (raw) => {
			const user = ctx.user || "recruta";
			appendOut(`${user}@polyctf:${prettyCwd(ctx.cwd)} ${user === "root" ? "#" : "$"} ${raw}`, "term-cmd");
			const res = fsm.runLine(ctx, raw);
			if (res.clear) clearScreen();
			if (res.out) appendOut(res.out, res.kind === "err" ? "term-out term-err" : res.kind === "ok" ? "term-out term-ok" : "term-out");
			histPos = ctx.history.length;
			draft = "";
			syncUI();
			screen.scrollTop = screen.scrollHeight;
		};

		["input", "keyup", "click", "select", "selectionchange"].forEach((ev) => input.addEventListener(ev, () => { syncCursor(); markTyping(); }));
		input.addEventListener("focus", () => inputWrap.classList.add("is-focused"));
		input.addEventListener("blur", () => inputWrap.classList.remove("is-focused"));

		input.addEventListener("keydown", (evt) => {
			if (ctx.ended) return;
			markTyping();
			if (evt.key === "Enter") {
				evt.preventDefault();
				const raw = input.value;
				input.value = "";
				exec(raw);
				return;
			}
			if (evt.key === "ArrowUp") {
				evt.preventDefault();
				if (histPos === ctx.history.length) draft = input.value;
				if (histPos > 0) histPos -= 1;
				input.value = ctx.history[histPos] || "";
				input.setSelectionRange(input.value.length, input.value.length);
				syncCursor();
				return;
			}
			if (evt.key === "ArrowDown") {
				evt.preventDefault();
				if (histPos < ctx.history.length) histPos += 1;
				input.value = histPos === ctx.history.length ? draft : ctx.history[histPos] || "";
				input.setSelectionRange(input.value.length, input.value.length);
				syncCursor();
				return;
			}
			if (evt.key === "Tab") {
				evt.preventDefault();
				const cursorPos = typeof input.selectionStart === "number" ? input.selectionStart : input.value.length;
				const res = window.PolyPrologueShell.complete(input.value, ctx.cwd, fsm.commandNames(), cursorPos, ctx);
				if (!res.matches.length) return;
				const before = input.value.slice(0, res.start);
				const after = input.value.slice(res.end);
				const curTok = input.value.slice(res.start, res.end);
				if (res.matches.length === 1) {
					const repl = res.matches[0] + (res.appendSpace ? " " : "");
					input.value = before + repl + after;
					const nextPos = before.length + repl.length;
					input.setSelectionRange(nextPos, nextPos);
				} else if (res.lcp && res.lcp.length > curTok.length) {
					input.value = before + res.lcp + after;
					const nextPos = before.length + res.lcp.length;
					input.setSelectionRange(nextPos, nextPos);
				} else {
					appendOut(res.matches.join("  "), "term-hint");
				}
				syncCursor();
				return;
			}
			if (evt.ctrlKey && evt.key.toLowerCase() === "l") {
				evt.preventDefault();
				clearScreen();
				return;
			}
			if (evt.ctrlKey && evt.key.toLowerCase() === "c") {
				evt.preventDefault();
				const user = ctx.user || "recruta";
				appendOut(`${user}@polyctf:${prettyCwd(ctx.cwd)} ${user === "root" ? "#" : "$"} ${input.value}^C`, "term-cmd");
				input.value = "";
				draft = "";
				syncCursor();
			}
		});

		let setObjectivesCollapsed = () => {};
		const showObjectivesBtn = button("Mostrar objetivos", "btn-ghost btn-sm", () => setObjectivesCollapsed(false), { "aria-expanded": "false" });
		showObjectivesBtn.hidden = true;

		const chrome = box(
			"div",
			{ class: "term-chrome" },
			box("div", { class: "term-dots", "aria-hidden": "true" }, el("span", { class: "tdot tdot-r" }), el("span", { class: "tdot tdot-y" }), el("span", { class: "tdot tdot-g" })),
			titleEl,
			box(
				"div",
				{ class: "term-chrome-actions" },
				showObjectivesBtn,
				button("Reiniciar", "btn-ghost btn-sm", () => {
					fsm.resetState(ctx);
					ctx.user = "recruta";
					ctx.ended = false;
					histPos = 0;
					draft = "";
					input.value = "";
					clearScreen();
					appendOut(data.BANNER, "term-banner");
					syncUI();
					input.focus();
				}),
			),
		);

		const terminal = box("div", { class: "term-window" }, chrome, screen);
		screen.addEventListener("click", (e) => {
			if (ctx.ended) return;
			const sel = window.getSelection();
			if ((sel && sel.toString()) || e.target.closest("button")) return;
			input.focus();
		});

		const head = box(
			"header",
			{ class: "screen-head" },
			button("← Academia", "btn-ghost", () => navigate("#academy")),
			button("Menu", "btn-ghost", () => navigate("#menu")),
			el("h1", null, "Terminal de Campo · Jornada 0"),
		);

		const asideBody = box("div", { class: "pr-aside-body" }, checklist, completeCard);
		const aside = box("aside", { class: "card pr-aside" });
		const layout = box("div", { class: "pr-layout" }, terminal, aside);
		const hideBtn = button("Ocultar", "btn-ghost btn-sm", () => setObjectivesCollapsed(true), { "aria-expanded": "true" });
		setObjectivesCollapsed = (collapsed) => {
			layout.classList.toggle("objectives-collapsed", collapsed);
			showObjectivesBtn.hidden = !collapsed;
			hideBtn.setAttribute("aria-expanded", collapsed ? "false" : "true");
			showObjectivesBtn.setAttribute("aria-expanded", collapsed ? "false" : "true");
		};
		aside.append(box("div", { class: "row-between pr-aside-head" }, el("h2", null, "Objetivos"), hideBtn), asideBody);

		container.replaceChildren(box("section", { class: "screen" }, head, layout));
		appendOut(data.BANNER, "term-banner");
		syncUI();
		input.focus();
	}

	window.PolyPrologue = { render };
})();
