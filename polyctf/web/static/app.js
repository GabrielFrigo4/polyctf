(() => {
	"use strict";

	const { el, box, button, apiGet, showError } = window.PolyAPI;
	const { register, navigate, start } = window.PolyRouter;

	const OS_FALLBACK = [
		"debian",
		"devuan",
		"rocky",
		"alpine",
		"freebsd",
		"openbsd",
		"netbsd",
		"omnios",
	];

	function back(label) {
		return button(label || "← Menu", "btn-ghost", () => navigate("#menu"));
	}

	/** Render a delegated academy/prologue module or a notice when absent. */
	function delegate(ns, title) {
		return (container) => {
			if (window[ns] && typeof window[ns].render === "function")
				return window[ns].render(container);
			container.append(
				box(
					"section",
					{ class: "screen" },
					back(),
					el("h1", null, title),
					el("p", { class: "muted" }, "Módulo indisponível."),
				),
			);
			return undefined;
		};
	}

	async function renderAlmanac(container) {
		const store = window.PolyStore;
		const tracks = (await store.loadTracks(null)).filter((t) => t.has_almanac);
		const select = el("select", {
			class: "select",
			id: "almanac-track",
			"aria-label": "Trilha",
		});
		tracks.forEach((t) => select.append(el("option", { value: t.id }, `${t.codename}`)));
		const slot = el("div", { class: "almanac-slot" });
		const show = () => {
			const t = tracks.find((x) => x.id === select.value);
			slot.replaceChildren(
				t
					? window.PolyOpsIntel.almanacPanel(t)
					: el("p", { class: "muted" }, "Nenhum almanaque disponível."),
			);
		};
		select.addEventListener("change", show);
		container.append(
			box(
				"section",
				{ class: "screen" },
				box("header", { class: "screen-head" }, back(), el("h1", null, "Almanaque")),
				box("div", { class: "card" }, select, slot),
			),
		);
		show();
	}

	async function renderOptions(container) {
		const doctor = await apiGet("/api/doctor").catch(() => ({}));
		const info = el(
			"p",
			{ class: "muted" },
			`Host: ${doctor.host_os || "?"} · Aceleração: ${doctor.accel || "?"} · ${doctor.ready ? "Pronto" : "Dry-Run"}`,
		);
		const theme = button("Alternar tema claro/escuro", "", () =>
			window.PolyStore.toggleTheme(),
		);
		const reset = button("Esquecer última operação", "btn-warn", () => {
			window.PolyStore.clearLastOp();
			reset.textContent = "Esquecida";
		});
		container.append(
			box(
				"section",
				{ class: "screen" },
				box("header", { class: "screen-head" }, back(), el("h1", null, "Opções")),
				box("div", { class: "card" }, info, theme, reset),
			),
		);
	}

	async function init() {
		window.PolyStore.applyTheme();
		const cat = await apiGet("/api/catalog").catch(() => null);
		const extra = cat && Array.isArray(cat.vm_oses) ? cat.vm_oses : [];
		window.PolyAttackBox.initAttackBox([...new Set([...OS_FALLBACK, ...extra])]);
		register("menu", (c) => window.PolyMenu.render(c));
		register("select/:kind", (c, p) => window.PolySelect.render(c, p));
		register("lobby/:trackId", (c, p) => window.PolyLobby.render(c, p));
		register("op/:trackId/:osId/:level", (c, p) => window.PolyOps.render(c, p));
		register("academy", delegate("PolyAcademy", 'Academia "Sun Tzu"'));
		register("prologue", delegate("PolyPrologue", "Prólogo"));
		register("almanac", renderAlmanac);
		register("options", renderOptions);
		document.addEventListener("poly:route", (evt) => {
			showError("");
			window.PolyAttackBox.setToggleVisible(evt.detail.path.startsWith("op/"));
		});
		start();
	}

	document.addEventListener("DOMContentLoaded", init);
})();
