(() => {
	"use strict";

	const MISSIONS = [
		{
			id: "m1",
			title: "1. Reconhecimento inicial",
			hint: "Leia briefing.txt com cat (ex.: cat briefing.txt).",
			check: (ctx) => ctx.readFiles.has("/home/recruta/briefing.txt"),
		},
		{
			id: "m2",
			title: "2. Mapear serviço local",
			hint: "Use ps aux, ss/netstat ou cat /srv/ledger/ledger.conf.",
			check: (ctx) =>
				ctx.ran.has("ps") ||
				ctx.ran.has("ss") ||
				ctx.ran.has("netstat") ||
				ctx.readFiles.has("/srv/ledger/ledger.conf"),
		},
		{
			id: "m3",
			title: "3. Investigar permissões e pista",
			hint: "Inspecione /srv/ledger (stat, strings, find ou trace-summary 412) até ler /srv/ledger/pub/handoff.txt.",
			check: (ctx) =>
				ctx.readFiles.has("/srv/ledger/pub/handoff.txt") ||
				Boolean(ctx.inspected && ctx.inspected.has("ledger")),
		},
		{
			id: "m4",
			title: "4. Capturar e enviar a flag",
			hint: "Extraia a flag em /srv/ledger/pub/handoff.txt e rode: submit FIELD{...}",
			check: (ctx) => ctx.solved,
		},
	];

	const BANNER = [
		"Terminal de Campo · Jornada 0 — BusyBox-JS (Linux read-only)",
		"“Conhece o terreno e a ti mesmo; em cem batalhas nunca correrás perigo.” — Sun Tzu",
		"Atalhos: Tab (completar), ↑/↓ (histórico), Ctrl+L (limpar), Ctrl+C (cancelar). Digite 'help'.",
	].join("\n");

	window.PolyPrologueData = { MISSIONS, BANNER };
})();
