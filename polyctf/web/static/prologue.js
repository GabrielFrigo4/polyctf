(() => {
	"use strict";

	const D = window.PolyPrologueData;
	const FSM = window.PolyPrologueFSM;
	const h = (tag, attrs, text) => window.PolyAPI.el(tag, attrs, text);

	/**
	 * Renderiza o terminal simulado da Jornada 0.
	 * @param {HTMLElement} container Elemento raiz a preencher.
	 * @returns {void}
	 */
	function render(container) {
		const wrap = h("section", { class: "pr-wrap", "aria-labelledby": "pr-title" });
		const progress = h("div", { class: "pr-progress" });
		const goal = h("p", { class: "pr-goal" });
		const term = h("div", {
			class: "pr-term",
			id: "pr-output",
			role: "log",
			"aria-live": "polite",
			"aria-label": "Saída do terminal",
		});
		const input = h("input", {
			class: "pr-input",
			id: "pr-input",
			type: "text",
			autocomplete: "off",
			spellcheck: "false",
			"aria-label": "Comando",
		});
		const form = h("form", { class: "pr-form", autocomplete: "off" });
		const cta = h("button", { type: "button", class: "pr-cta" }, "Iniciar Jornada 1");
		form.append(
			h("label", { class: "pr-prompt", for: "pr-input" }, "recruta@polyctf:$"),
			input,
		);
		cta.addEventListener("click", () => {
			window.location.hash = D.NEXT_HASH;
		});

		const print = (lines, cls) => {
			[]
				.concat(lines)
				.forEach((l) =>
					term.appendChild(h("p", { class: `pr-line ${cls || ""}`.trim() }, l)),
				);
			term.scrollTop = term.scrollHeight;
		};

		const paint = (state) => {
			const total = D.missions.length;
			progress.replaceChildren(
				h("span", {}, `Missão ${Math.min(state.mission + 1, total)}/${total}`),
			);
			D.missions.forEach((m, i) => {
				const cls =
					i < state.mission
						? "pr-pip is-done"
						: i === state.mission
							? "pr-pip is-current"
							: "pr-pip";
				progress.appendChild(
					h("span", {
						class: cls,
						title: m.title,
						role: "img",
						"aria-label": `${m.title}: ${i < state.mission ? "concluída" : "pendente"}`,
					}),
				);
			});
			goal.textContent =
				state.mission < total
					? `Objetivo — ${D.missions[state.mission].title}: ${D.missions[state.mission].goal}`
					: "Jornada 0 concluída. Você conhece o terreno.";
			cta.hidden = state.mission < total;
		};

		const fsm = FSM.create({
			print,
			clear: () => term.replaceChildren(),
			onUpdate: paint,
		});

		form.addEventListener("submit", (ev) => {
			ev.preventDefault();
			const line = input.value.trim();
			input.value = "";
			if (line) fsm.exec(line);
		});

		wrap.append(
			h("h2", { id: "pr-title" }, "Jornada 0 · Sun Tzu"),
			h(
				"p",
				{},
				"“Conheça o terreno e o inimigo.” Quatro microdesafios guiados num terminal simulado, sem risco para o seu sistema.",
			),
			progress,
			goal,
			term,
			form,
			cta,
		);
		container.replaceChildren(wrap);
		print("Terminal simulado. Digite help para começar.", "pr-sys");
		paint(fsm.state);
		input.focus();
	}

	window.PolyPrologue = { render };
})();
