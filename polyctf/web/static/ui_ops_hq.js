(() => {
	"use strict";

	const { el, box, button, apiGet, apiPost } = window.PolyAPI;

	function hintsBlock(level) {
		const wrap = box("div", { class: "hints" });
		(level.hints || []).forEach((hint, idx) => {
			const slot = el("div", { class: "hint-slot" });
			const reveal = button(`Revelar Dica ${idx + 1}`, "", () =>
				slot.replaceChildren(el("p", { class: "hint" }, `Dica ${idx + 1}: ${hint}`)),
			);
			slot.append(reveal);
			wrap.append(slot);
		});
		return wrap;
	}

	function chatBlock(track, osId, level) {
		const holder = el("div", { class: "hq-chat" });
		apiGet("/api/hq/status")
			.then((st) => {
				if (!st || st.available === false) {
					return holder.append(el("p", { class: "muted" }, "HQ Offline (opcional)"));
				}
				const input = el("input", {
					class: "input",
					type: "text",
					autocomplete: "off",
					"aria-label": "Pergunta ao HQ",
					placeholder: "Pergunte ao Operador HQ",
				});
				const out = el("div", {
					class: "feedback",
					role: "status",
					"aria-live": "polite",
				});
				const form = box(
					"form",
					{ class: "flag-form" },
					input,
					button("Perguntar", "", null, { type: "submit" }),
				);
				form.addEventListener("submit", async (evt) => {
					evt.preventDefault();
					const res = await apiPost("/api/hq/ask", {
						track_id: track.id,
						question: input.value,
						os_id: osId,
						level: level.number,
					});
					out.textContent =
						res.ok && res.data.available !== false
							? res.data.answer || ""
							: "HQ Offline (opcional)";
				});
				holder.append(form, out);
			})
			.catch(() => holder.append(el("p", { class: "muted" }, "HQ Offline (opcional)")));
		return holder;
	}

	/** Render the on-demand hints and optional HQ chat panel. */
	function panel(track, osId, level) {
		return box(
			"section",
			{ class: "card hq-panel" },
			el("h2", null, "Operador HQ"),
			hintsBlock(level),
			chatBlock(track, osId, level),
		);
	}

	window.PolyOpsHQ = { panel };
})();
