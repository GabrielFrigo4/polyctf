(() => {
	"use strict";

	const { el, box } = window.PolyAPI;

	const TITLES = { campaign: "Trilhas", challenge: "Desafios" };
	const DIFF_ORDER = { sandbox: 0, tutorial: 1, easy: 2, medium: 3, hard: 4 };
	const DIFF_LABELS = {
		sandbox: "Sandbox",
		tutorial: "Tutorial",
		easy: "Fácil",
		medium: "Médio",
		hard: "Difícil",
	};
	const HOST_LABELS = {
		vps: "VPS",
		cloud: "Nuvem",
		paas: "PaaS",
		shared: "Compartilhada",
		homelab: "Homelab",
	};
	const CRAFT_LABELS = {
		"ai-vibe": "Gerado por IA",
		"ai-assisted": "IA Assistida",
		"handcrafted-dev": "Código Manual",
		"artisan-sec": "Código Seguro",
		"enterprise-sec": "Corporativo",
	};
	const LIFE_LABELS = {
		pet: "Persistente",
		cattle: "Efêmero",
		drifted: "Com Desvio",
	};
	const FOCUS_LABELS = {
		frontend: "Frontend",
		backend: "Backend",
		logic: "Lógica",
		os: "SO",
		binary: "Binário",
		fullstack: "Full-Stack",
	};
	const RUNTIME_LABELS = {
		qemu: "VM Nativa",
		bhyve: "VM Nativa",
		kvm: "VM Nativa",
		incus: "Container",
		jail: "Container",
		podman: "Container",
		docker: "Container",
		hybrid: "VM / Container",
	};

	function badge(text, cls, title) {
		const attrs = { class: `pill ${cls || ""}`.trim() };
		if (title) attrs.title = title;
		return el("span", attrs, text);
	}

	function osIconEl(osId) {
		if (window.PolyOSIcons && typeof window.PolyOSIcons.renderOsIcon === "function") {
			const node = window.PolyOSIcons.renderOsIcon(osId, 16);
			if (node) return node;
		}
		const img = el("img", {
			src: `/os_icons/${encodeURIComponent(osId)}.svg`,
			alt: osId,
			title: osId,
			class: "os-icon-sm",
			loading: "lazy",
		});
		img.addEventListener("error", () => {
			img.hidden = true;
		});
		return img;
	}

	function compareTracks(a, b) {
		const da = Object.prototype.hasOwnProperty.call(DIFF_ORDER, a.difficulty)
			? DIFF_ORDER[a.difficulty]
			: 99;
		const db = Object.prototype.hasOwnProperty.call(DIFF_ORDER, b.difficulty)
			? DIFF_ORDER[b.difficulty]
			: 99;
		if (da !== db) return da - db;
		return String(a.codename || a.id || "").localeCompare(
			String(b.codename || b.id || ""),
			"pt-BR",
		);
	}

	function formatIsa(raw) {
		const s = String(raw || "").trim();
		if (/^x86[-_]64[-_]v1$/i.test(s)) return "x86-64";
		return s;
	}

	function buildLegend() {
		const groups = [
			["Dificuldade", "tag-diff tag-diff-sandbox", Object.values(DIFF_LABELS), "Complexidade e escopo da missão."],
			["Foco", "tag-focus", Object.values(FOCUS_LABELS), "Superfície de ataque ou disciplina principal."],
			["Hospedagem", "tag-env", Object.values(HOST_LABELS), "Modelo de hospedagem do ambiente alvo."],
			["Construção", "tag-env", Object.values(CRAFT_LABELS), "Perfil de autoria e endurecimento do código."],
			["Ciclo", "tag-env", Object.values(LIFE_LABELS), "Persistência ou desvio operacional do host."],
			["Runtime", "pill-muted", ["VM Nativa", "Container", "VM / Container"], "Motor de isolamento suportado pelo alvo."],
			["Status", "pill-ok", ["Concluído", "Em Progresso", "Ativo"], "Situação atual da operação e instância."],
			["ISA", "pill-warn", ["x86-64", "amd64", "arm64"], "Microarquitetura mínima exigida pelo alvo."],
			["Recursos", "tag-res", ["Dossiê", "Almanaque", "Verificador"], "Apoio integrado e checagem automática."],
		];
		const tbody = el("tbody");
		groups.forEach(([family, cls, items, desc]) => {
			const chips = box("div", { class: "legend-chips" }, ...items.map((lbl) => badge(lbl, cls)));
			tbody.append(
				el("tr", null, [
					el("td", null, el("strong", null, family)),
					el("td", null, chips),
					el("td", null, desc),
				]),
			);
		});
		return el("details", { class: "card tag-legend" }, [
			el("summary", null, "Legenda completa das tags"),
			box(
				"div",
				{ class: "table-wrap" },
				el("table", { class: "matrix legend-table" }, [
					el("thead", null, el("tr", null, [
						el("th", null, "Família"),
						el("th", null, "Opções possíveis"),
						el("th", null, "Significado"),
					])),
					tbody,
				]),
			),
		]);
	}

	window.PolySelectData = {
		TITLES,
		DIFF_LABELS,
		HOST_LABELS,
		CRAFT_LABELS,
		LIFE_LABELS,
		FOCUS_LABELS,
		RUNTIME_LABELS,
		badge,
		formatIsa,
		osIconEl,
		compareTracks,
		buildLegend,
	};
})();
