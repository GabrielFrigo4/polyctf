(() => {
	"use strict";

	const { el, box, button, apiGet, getMeta, apiShutdown, showError } = window.PolyAPI;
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

	function delegate(ns, title) {
		return (container, params) => {
			if (window[ns] && typeof window[ns].render === "function") {
				return window[ns].render(container, params || {});
			}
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

	async function refreshDoctorPill(existingDoctor) {
		const pill = document.getElementById("doctor-pill");
		if (!pill) return null;
		const info = existingDoctor || (await apiGet("/api/doctor").catch(() => null));
		if (!info) {
			pill.textContent = "Diagnóstico: indisponível";
			pill.className = "pill pill-doctor pill-warn";
			return null;
		}
		const osLabel = info.host_os || info.platform || "host";
		const driver = info.vm_driver || info.accel || "vm";
		if (info.ready) {
			pill.textContent = `Host OK · ${osLabel} (${driver})`;
			pill.className = "pill pill-doctor pill-ok";
		} else {
			pill.textContent = `Host Pendente · ${osLabel} (${driver})`;
			pill.className = "pill pill-doctor pill-warn";
		}
		return info;
	}

	function wireAudioToggles() {
		const sfxBtn = document.getElementById("sfx-toggle");
		const ambBtn = document.getElementById("ambient-toggle");
		if (sfxBtn) {
			const sync = () => {
				const muted = window.PolySFX && window.PolySFX.isMuted ? window.PolySFX.isMuted() : false;
				sfxBtn.textContent = muted ? "SFX: Mudo" : "SFX: On";
				sfxBtn.setAttribute("aria-pressed", muted ? "false" : "true");
			};
			sync();
			sfxBtn.addEventListener("click", () => {
				const sfx = window.PolySFX;
				if (!sfx) return;
				const next = !(sfx.isMuted ? sfx.isMuted() : false);
				if (sfx.setMuted) sfx.setMuted(next);
				sync();
				if (!next) window.PolyStore.playSfx("click");
			});
		}
		if (ambBtn) {
			const sync = () => {
				const on =
					window.PolyAmbient && window.PolyAmbient.isPlaying
						? window.PolyAmbient.isPlaying()
						: false;
				ambBtn.textContent = on ? "Amb: On" : "Amb: Off";
				ambBtn.setAttribute("aria-pressed", on ? "true" : "false");
			};
			sync();
			ambBtn.addEventListener("click", () => {
				const amb = window.PolyAmbient;
				if (!amb) return;
				const on = amb.isPlaying ? amb.isPlaying() : false;
				if (on && amb.stop) amb.stop();
				else if (!on && amb.start) amb.start();
				sync();
			});
		}
	}

	function wireTopbar() {
		wireAudioToggles();
		const port = getMeta("polyctf-port");
		const addr = document.getElementById("topbar-addr");
		if (addr && port) addr.textContent = `127.0.0.1:${port}`;
		const doctorPill = document.getElementById("doctor-pill");
		if (doctorPill) {
			doctorPill.addEventListener("click", () => navigate("#options"));
		}
		const btn = document.getElementById("shutdown-topbar");
		if (!btn) return;
		let armed = false;
		btn.addEventListener("click", async () => {
			if (!armed) {
				armed = true;
				btn.textContent = "Confirmar?";
				setTimeout(() => {
					armed = false;
					btn.textContent = "Encerrar";
				}, 4000);
				return;
			}
			await apiShutdown();
		});
	}

	function wireEscapeNavigation() {
		document.addEventListener("keydown", (evt) => {
			if (evt.key !== "Escape") return;
			const tag = (document.activeElement && document.activeElement.tagName) || "";
			if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
			const drawer = document.getElementById("attackbox-panel");
			if (drawer && !drawer.hidden) {
				drawer.hidden = true;
				const toggle = document.getElementById("attackbox-toggle");
				if (toggle) toggle.focus();
				return;
			}
			const raw = window.location.hash.replace(/^#/, "");
			if (!raw || raw === "menu") return;
			if (raw.startsWith("op/")) {
				const parts = raw.split("/");
				navigate(`#lobby/${parts[1] || ""}`);
			} else if (raw.startsWith("lobby/")) {
				navigate("#select/campaign");
			} else if (raw === "prologue") {
				navigate("#academy");
			} else {
				navigate("#menu");
			}
		});
	}

	async function init() {
		window.PolyStore.applyTheme();
		wireTopbar();
		wireEscapeNavigation();
		const [cat] = await Promise.all([
			apiGet("/api/catalog").catch(() => null),
			window.PolyStore.refreshRuntime().catch(() => null),
			refreshDoctorPill(),
		]);
		const extra = cat && Array.isArray(cat.vm_oses) ? cat.vm_oses : [];
		window.PolyAttackBox.initAttackBox([...new Set([...OS_FALLBACK, ...extra])]);
		register("menu", delegate("PolyMenu", "Menu Principal"));
		register("select/:kind", (c, p) => window.PolySelect.render(c, p));
		register("lobby/:trackId", (c, p) => window.PolyLobby.render(c, p));
		register("op/:trackId/:osId/:level", (c, p) => window.PolyOps.render(c, p));
		register("academy", delegate("PolyAcademy", "Academia PolyCTF"));
		register("prologue", delegate("PolyPrologue", "Jornada 0: Sun Tzu"));
		register("almanac/manual/:manualTrackId", delegate("PolyAlmanac", "Almanaque"));
		register("almanac/:term", delegate("PolyAlmanac", "Almanaque"));
		register("almanac", delegate("PolyAlmanac", "Almanaque"));
		register("options", delegate("PolyOptions", "Opções"));
		document.addEventListener("poly:route", (evt) => {
			showError("");
			window.PolyAttackBox.setToggleVisible(evt.detail.path.startsWith("op/"));
		});
		start();
	}

	window.PolyApp = { refreshDoctorPill };
	document.addEventListener("DOMContentLoaded", init);
})();
