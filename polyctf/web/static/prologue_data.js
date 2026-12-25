(() => {
	"use strict";

	const MISSIONS = [
		{
			id: "m1",
			title: "1. Reconhecimento inicial",
			hint: "Leia briefing.txt com cat ou liste arquivos com ls -la.",
			check: (ctx) =>
				ctx.readFiles.has("/home/recruta/briefing.txt") || ctx.ran.has("uname"),
		},
		{
			id: "m2",
			title: "2. Mapear serviço local",
			hint: "Use ps aux, ss ou cat /srv/ledger/ledger.conf para achar o processo ativo.",
			check: (ctx) =>
				ctx.ran.has("ps") ||
				ctx.ran.has("ss") ||
				ctx.readFiles.has("/srv/ledger/ledger.conf"),
		},
		{
			id: "m3",
			title: "3. Investigar permissões e pista",
			hint: "Use stat, strings, trace-summary 412 ou find /srv/ledger para descobrir o vazamento.",
			check: (ctx) =>
				ctx.ran.has("find") ||
				ctx.ran.has("strings") ||
				ctx.ran.has("trace-summary") ||
				ctx.readFiles.has("/srv/ledger/pub/handoff.txt"),
		},
		{
			id: "m4",
			title: "4. Capturar e enviar a flag",
			hint: "Extraia a flag em /srv/ledger/pub/handoff.txt e rode: submit SUNTZU{...}",
			check: (ctx) => ctx.solved,
		},
	];

	const BANNER = [
		"PolyCTF BusyBox-JS v0.3 — Terminal Prático da Jornada 0 (Sun Tzu)",
		"Dica: digite 'help' para ver os comandos, use Tab para completar e setas ↑/↓ para histórico.",
	].join("\n");

	window.PolyPrologueData = { MISSIONS, BANNER };
})();
