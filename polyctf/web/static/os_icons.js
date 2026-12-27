(() => {
	"use strict";

	const SVG_NS = "http://www.w3.org/2000/svg";

	const OS_LABELS = Object.freeze({
		windows: "Windows",
		ubuntu: "Ubuntu",
		debian: "Debian",
		devuan: "Devuan",
		alpine: "Alpine Linux",
		rocky: "Rocky Linux",
		almalinux: "AlmaLinux",
		arch: "Arch Linux",
		artix: "Artix Linux",
		freebsd: "FreeBSD",
		openbsd: "OpenBSD",
		netbsd: "NetBSD",
		omnios: "OmniOS",
		illumos: "illumos",
		smartos: "SmartOS",
		openindiana: "OpenIndiana",
		macos: "macOS",
		linux: "Linux",
		kali: "Kali Linux",
		amazonlinux: "Amazon Linux",
		oraclelinux: "Oracle Linux",
		azurelinux: "Azure Linux",
		flatcar: "Flatcar Linux",
		talos: "Talos Linux",
		fedora: "Fedora",
		chimera: "Chimera Linux",
		gentoo: "Gentoo",
		void: "Void Linux",
		dragonfly: "DragonFly BSD",
		nixos: "NixOS",
		opensuse: "openSUSE",
		qubes: "Qubes OS",
		slackware: "Slackware",
	});

	const ALLOWED_OS = new Set(Object.keys(OS_LABELS));

	function normalizeOsId(osId) {
		const raw = String(osId || "")
			.trim()
			.toLowerCase()
			.replace(/[^a-z0-9]/g, "");
		if (ALLOWED_OS.has(raw)) return raw;
		if (raw.includes("win")) return "windows";
		if (raw.includes("ubuntu")) return "ubuntu";
		if (raw.includes("debian")) return "debian";
		if (raw.includes("devuan")) return "devuan";
		if (raw.includes("alpine")) return "alpine";
		if (raw.includes("rocky")) return "rocky";
		if (raw.includes("alma")) return "almalinux";
		if (raw.includes("artix")) return "artix";
		if (raw.includes("arch")) return "arch";
		if (raw.includes("dragonfly")) return "dragonfly";
		if (raw.includes("freebsd")) return "freebsd";
		if (raw.includes("openbsd")) return "openbsd";
		if (raw.includes("netbsd")) return "netbsd";
		if (raw.includes("smartos")) return "smartos";
		if (raw.includes("openindiana") || raw === "oi") return "openindiana";
		if (raw.includes("omnios")) return "omnios";
		if (raw.includes("illumos")) return "illumos";
		if (raw.includes("macos") || raw.includes("darwin") || raw.includes("osx")) return "macos";
		if (raw.includes("kali")) return "kali";
		if (raw.includes("amazon") || raw === "amzn") return "amazonlinux";
		if (raw.includes("oracle") || raw === "ol") return "oraclelinux";
		if (raw.includes("azure") || raw.includes("mariner")) return "azurelinux";
		if (raw.includes("flatcar")) return "flatcar";
		if (raw.includes("talos")) return "talos";
		if (raw.includes("fedora")) return "fedora";
		if (raw.includes("chimera")) return "chimera";
		if (raw.includes("gentoo")) return "gentoo";
		if (raw.includes("void")) return "void";
		if (raw.includes("nixos") || raw === "nix") return "nixos";
		if (raw.includes("opensuse") || raw.includes("suse")) return "opensuse";
		if (raw.includes("qubes")) return "qubes";
		if (raw.includes("slackware") || raw.includes("slack")) return "slackware";
		if (raw.includes("linux")) return "linux";
		return "";
	}

	function createFallbackSvg(size, label) {
		const s = Math.max(12, Math.min(128, Number(size) || 20));
		const svg = document.createElementNS(SVG_NS, "svg");
		svg.setAttribute("viewBox", "0 0 24 24");
		svg.setAttribute("width", String(s));
		svg.setAttribute("height", String(s));
		svg.setAttribute("class", "os-icon os-icon-fallback");
		svg.setAttribute("role", "img");
		svg.setAttribute("aria-label", label || "Sistema operacional");
		const rect = document.createElementNS(SVG_NS, "rect");
		rect.setAttribute("x", "3");
		rect.setAttribute("y", "4");
		rect.setAttribute("width", "18");
		rect.setAttribute("height", "14");
		rect.setAttribute("rx", "2");
		rect.setAttribute("fill", "none");
		rect.setAttribute("stroke", "currentColor");
		rect.setAttribute("stroke-width", "1.8");
		const path = document.createElementNS(SVG_NS, "path");
		path.setAttribute("d", "M7 9l3 2.5L7 14M12 14h5M8 20h8");
		path.setAttribute("fill", "none");
		path.setAttribute("stroke", "currentColor");
		path.setAttribute("stroke-width", "1.8");
		path.setAttribute("stroke-linecap", "round");
		path.setAttribute("stroke-linejoin", "round");
		svg.appendChild(rect);
		svg.appendChild(path);
		return svg;
	}

	function renderOsIcon(osId, size) {
		const s = Math.max(12, Math.min(128, Number(size) || 20));
		const key = normalizeOsId(osId);
		const label = key ? OS_LABELS[key] : String(osId || "OS");
		if (!key) return createFallbackSvg(s, label);
		const img = document.createElement("img");
		img.src = `/os_icons/${key}.svg`;
		img.alt = label;
		img.title = label;
		img.width = s;
		img.height = s;
		img.className = `os-icon os-icon-${key}`;
		img.loading = "lazy";
		img.decoding = "async";
		return img;
	}

	window.PolyOSIcons = {
		OS_LABELS,
		ALLOWED_OS: Object.freeze(Array.from(ALLOWED_OS)),
		normalizeOsId,
		renderOsIcon,
		icon: renderOsIcon,
	};
})();
