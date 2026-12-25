(() => {
	"use strict";

	const { el, box, button } = window.PolyAPI;
	const { navigate } = window.PolyRouter;

	function render(container) {
		const fsm = window.PolyPrologueFSM;
		const data = window.PolyPrologueData;
		const ctx = fsm.createState();
		let histPos = ctx.history.length;

		const log = el("div", { class: "term-log", role: "log", "aria-live": "polite" });
		const promptEl = el("span", { class: "term-prompt" }, fsm.formatPrompt(ctx.cwd));
		const titleEl = el("span", { class: "term-title" }, "recruta@polyctf:~ — sh");
		const input = el("input", {
			type: "text",
			class: "term-input",
			autocomplete: "off",
			spellcheck: "false",
			"aria-label": "Linha de comando do terminal Sun Tzu",
			placeholder: "digite um comando (ex.: ls -la, cat briefing.txt, help)...",
		});
		const cursor = el("span", { class: "term-cursor", "aria-hidden": "true" }, " ");
		const checklist = el("ul", { class: "pr-missions" });

		const appendOut = (text, cls) => {
			if (!text) return;
			log.append(el("pre", { class: `term-line ${cls || ""}`.trim() }, text));
			log.scrollTop = log.scrollHeight;
		};

		const syncUI = () => {
			const p = fsm.formatPrompt(ctx.cwd);
			promptEl.textContent = p;
			titleEl.textContent = `${p.replace(/\$$/, "")} — sh`;
			checklist.replaceChildren();
			data.MISSIONS.forEach((m) => {
				const done = m.check(ctx);
				checklist.append(
					box(
						"li",
						{ class: done ? "pr-m is-done" : "pr-m" },
						el("strong", null, `${done ? "✔ " : "○ "}${m.title}`),
						el("small", { class: "muted" }, m.hint),
					),
				);
			});
		};

		const exec = (raw) => {
			const promptNow = fsm.formatPrompt(ctx.cwd);
			appendOut(`${promptNow} ${raw}`, "term-cmd");
			const res = fsm.runLine(ctx, raw);
			if (res.clear) log.replaceChildren();
			if (res.out) appendOut(res.out, "term-out");
			histPos = ctx.history.length;
			syncUI();
		};

		input.addEventListener("keydown", (evt) => {
			if (evt.key === "Enter") {
				evt.preventDefault();
				const raw = input.value;
				input.value = "";
				exec(raw);
				return;
			}
			if (evt.key === "ArrowUp") {
				evt.preventDefault();
				if (histPos > 0) histPos -= 1;
				input.value = ctx.history[histPos] || "";
				return;
			}
			if (evt.key === "ArrowDown") {
				evt.preventDefault();
				if (histPos < ctx.history.length) histPos += 1;
				input.value = ctx.history[histPos] || "";
				return;
			}
			if (evt.key === "Tab") {
				evt.preventDefault();
				const matches = window.PolyPrologueShell.complete(
					input.value,
					ctx.cwd,
					fsm.commandNames(),
				);
				if (matches.length === 1) {
					const parts = input.value.split(/\s+/);
					parts[parts.length - 1] = matches[0];
					input.value = parts.join(" ");
				} else if (matches.length > 1) {
					appendOut(matches.join("  "), "term-hint");
				}
				return;
			}
			if (evt.ctrlKey && evt.key.toLowerCase() === "l") {
				evt.preventDefault();
				log.replaceChildren();
				return;
			}
			if (evt.ctrlKey && evt.key.toLowerCase() === "c") {
				evt.preventDefault();
				appendOut(`${fsm.formatPrompt(ctx.cwd)} ${input.value}^C`, "term-cmd");
				input.value = "";
			}
		});

		const chrome = box(
			"div",
			{ class: "term-chrome" },
			box(
				"div",
				{ class: "term-dots", "aria-hidden": "true" },
				el("span", { class: "tdot tdot-r" }),
				el("span", { class: "tdot tdot-y" }),
				el("span", { class: "tdot tdot-g" }),
			),
			titleEl,
			button("Reiniciar", "btn-ghost", () => {
				fsm.resetState(ctx);
				log.replaceChildren();
				appendOut(data.BANNER, "term-banner");
				syncUI();
				input.focus();
			}),
		);

		const inputRow = box("div", { class: "term-input-row" }, promptEl, input, cursor);
		const terminal = box("div", { class: "term-window" }, chrome, log, inputRow);
		terminal.addEventListener("click", () => input.focus());

		const head = box(
			"header",
			{ class: "screen-head" },
			button("← Academia", "btn-ghost", () => navigate("#academy")),
			button("Menu", "btn-ghost", () => navigate("#menu")),
			el("h1", null, "Jornada 0: Terminal Sun Tzu"),
		);

		const aside = box(
			"aside",
			{ class: "card pr-aside" },
			el("h2", null, "Objetivos"),
			checklist,
		);
		container.replaceChildren(
			box(
				"section",
				{ class: "screen" },
				head,
				box("div", { class: "pr-layout" }, terminal, aside),
			),
		);
		appendOut(data.BANNER, "term-banner");
		syncUI();
		input.focus();
	}

	window.PolyPrologue = { render };
})();
