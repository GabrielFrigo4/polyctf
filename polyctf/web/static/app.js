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

	function iconEl(name, size) {
		const uiIcon = window.PolyUIIcons && window.PolyUIIcons.uiIcon;
		return typeof uiIcon === "function" ? uiIcon(name, size || 16) : null;
	}

	function back(label) {
		const btn = button("", "btn-ghost", () => navigate("#menu"));
		const svg = iconEl("arrowLeft", 16);
		if (svg) btn.append(svg, document.createTextNode(` ${label || "Menu"}`));
		else btn.textContent = label || "Menu";
		return btn;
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
			pill.textContent = "Host Pendente";
			pill.className = "pill pill-doctor pill-warn";
			return null;
		}
		const verEl = document.getElementById("topbar-version");
		if (verEl && info.version) { verEl.textContent = `v${info.version}`; verEl.hidden = false; }
		const driver = info.vm_driver || info.accel || "";
		const suffix = driver && driver !== "unavailable" ? ` · ${driver}` : "";
		if (info.ready) {
			pill.textContent = `Host OK${suffix}`;
			pill.className = "pill pill-doctor pill-ok";
		} else {
			pill.textContent = `Host Pendente${suffix}`;
			pill.className = "pill pill-doctor pill-warn";
		}
		return info;
	}

	function setIconBtn(btn, iconName, label, pressed) {
		btn.classList.add("btn", "btn-icon");
		btn.setAttribute("aria-pressed", pressed ? "true" : "false");
		btn.setAttribute("aria-label", label);
		btn.title = label;
		const svg = iconEl(iconName, 16);
		if (svg) btn.replaceChildren(svg);
		else btn.textContent = label;
	}

	function wireAudioToggles() {
		const sfxBtn = document.getElementById("sfx-toggle");
		const ambBtn = document.getElementById("ambient-toggle");
		if (sfxBtn) {
			const sync = () => {
				const sfx = window.PolySFX;
				const muted = sfx && sfx.isMuted ? Boolean(sfx.isMuted()) : sfx && sfx.getState ? Boolean(sfx.getState().muted) : false;
				setIconBtn(
					sfxBtn,
					muted ? "mute" : "volume",
					muted ? "Efeitos sonoros: mudo" : "Efeitos sonoros: ligado",
					!muted,
				);
			};
			sync();
			sfxBtn.addEventListener("click", () => {
				const sfx = window.PolySFX;
				if (!sfx) return;
				if (sfx.toggleMute) {
					sfx.toggleMute();
				} else if (sfx.setMuted) {
					const cur = sfx.isMuted ? Boolean(sfx.isMuted()) : sfx.getState ? Boolean(sfx.getState().muted) : false;
					sfx.setMuted(!cur);
				}
				sync();
				const nowMuted = sfx.isMuted ? Boolean(sfx.isMuted()) : sfx.getState ? Boolean(sfx.getState().muted) : false;
				if (!nowMuted && window.PolyStore && window.PolyStore.playSfx) window.PolyStore.playSfx("click");
			});
		}
		if (ambBtn) {
			const sync = () => {
				const amb = window.PolyAmbient;
				const enabled = amb && amb.getState ? !amb.getState().muted : true;
				setIconBtn(
					ambBtn,
					enabled ? "music" : "mute",
					enabled ? "Áudio ambiente: ligado" : "Áudio ambiente: desligado",
					enabled,
				);
			};
			sync();
			if (window.PolyAmbient && window.PolyAmbient.armAutoStart) {
				window.PolyAmbient.armAutoStart(sync);
			}
			ambBtn.addEventListener("click", () => {
				const amb = window.PolyAmbient;
				if (!amb) return;
				if (amb.toggle) amb.toggle();
				sync();
			});
		}
	}

	function syncHomeButton() {
		const homeBtn = document.getElementById("home-topbar");
		if (!homeBtn) return;
		const raw = window.location.hash.replace(/^#/, "");
		homeBtn.hidden = !raw || raw === "menu";
	}

	function wireTopbar() {
		wireAudioToggles();
		const homeBtn = document.getElementById("home-topbar");
		if (homeBtn) {
			homeBtn.addEventListener("click", () => navigate("#menu"));
			syncHomeButton();
		}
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
		const [cat, , doctor] = await Promise.all([
			apiGet("/api/catalog").catch(() => null),
			window.PolyStore.refreshRuntime().catch(() => null),
			refreshDoctorPill(),
		]);
		const extra = cat && Array.isArray(cat.vm_oses) ? cat.vm_oses : [];
		window.PolyAttackBox.initAttackBox(
			[...new Set([...OS_FALLBACK, ...extra])],
			doctor && doctor.host_os,
		);
		register("menu", delegate("PolyMenu", "Menu Principal"));
		register("select/:kind", (c, p) => window.PolySelect.render(c, p));
		register("lobby/:trackId", (c, p) => window.PolyLobby.render(c, p));
		register("op/:trackId/:osId/:level", (c, p) => window.PolyOps.render(c, p));
		register("academy", delegate("PolyAcademy", "Academia PolyCTF"));
		register("prologue", delegate("PolyPrologue", "Jornada 0: Terminal de Campo"));
		register("almanac/manual/:manualTrackId", delegate("PolyAlmanac", "Almanaque"));
		register("almanac/:term", delegate("PolyAlmanac", "Almanaque"));
		register("almanac", delegate("PolyAlmanac", "Almanaque"));
		register("options", delegate("PolyOptions", "Opções"));
		document.addEventListener("poly:route", () => {
			showError("");
			syncHomeButton();
		});
		start();
	}

	window.PolyApp = { refreshDoctorPill };
	document.addEventListener("DOMContentLoaded", init);
})();
