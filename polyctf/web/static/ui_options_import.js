(() => {
	"use strict";

	const { el, box, button, apiPost } = window.PolyAPI;

	function arrayBufferToBase64(buffer) {
		const bytes = new Uint8Array(buffer);
		const chunkSize = 0x8000;
		const chunks = [];
		for (let i = 0; i < bytes.length; i += chunkSize) {
			const sub = bytes.subarray(i, i + chunkSize);
			chunks.push(String.fromCharCode.apply(null, sub));
		}
		return btoa(chunks.join(""));
	}

	function buildImportCard() {
		const impSlot = el("div", { class: "smoke-slot", "aria-live": "polite" });
		const fileInput = el("input", {
			type: "file",
			accept: ".zip,.tar,.gz,.tgz",
			hidden: "",
		});
		const dirInput = el("input", {
			type: "file",
			webkitdirectory: "",
			multiple: "",
			hidden: "",
		});

		const handleUploadSuccess = async (res, fallbackLabel) => {
			if (!res.ok) {
				impSlot.textContent = `Falha na importação: ${(res.data && res.data.error) || `HTTP ${res.status}`}`;
				return;
			}
			const tid = res.data && res.data.track ? res.data.track.id : fallbackLabel;
			impSlot.textContent = `Pacote importado com sucesso: ${tid}`;
			if (window.PolyStore && window.PolyStore.refreshTracks)
				await window.PolyStore.refreshTracks();
		};

		const pickFileBtn = button("Selecionar arquivo (.zip / .tar.gz)", "btn-primary", () =>
			fileInput.click(),
		);
		const pickDirBtn = button("Selecionar pasta do pacote", "", () => dirInput.click());

		fileInput.addEventListener("change", async () => {
			const file = fileInput.files && fileInput.files[0];
			if (!file) return;
			pickFileBtn.disabled = true;
			pickDirBtn.disabled = true;
			impSlot.textContent = `Lendo e enviando ${file.name} (validação declarativa sem execução no host)...`;
			try {
				const buf = await file.arrayBuffer();
				const res = await apiPost("/api/packages/upload", {
					filename: file.name,
					content_base64: arrayBufferToBase64(buf),
				});
				await handleUploadSuccess(res, file.name);
			} catch (err) {
				impSlot.textContent = `Falha na importação: ${err.message || err}`;
			} finally {
				fileInput.value = "";
				pickFileBtn.disabled = false;
				pickDirBtn.disabled = false;
			}
		});

		dirInput.addEventListener("change", async () => {
			const fileList = Array.from(dirInput.files || []);
			if (!fileList.length) return;
			pickFileBtn.disabled = true;
			pickDirBtn.disabled = true;
			impSlot.textContent = `Lendo ${fileList.length} arquivo(s) da pasta (validação declarativa sem execução no host)...`;
			try {
				const files = [];
				for (const f of fileList) {
					const buf = await f.arrayBuffer();
					files.push({
						path: f.webkitRelativePath || f.name,
						content_base64: arrayBufferToBase64(buf),
					});
				}
				const res = await apiPost("/api/packages/upload", { files });
				await handleUploadSuccess(res, `${fileList.length} arquivo(s)`);
			} catch (err) {
				impSlot.textContent = `Falha na importação: ${err.message || err}`;
			} finally {
				dirInput.value = "";
				pickFileBtn.disabled = false;
				pickDirBtn.disabled = false;
			}
		});

		const srcInput = el("input", {
			type: "text",
			class: "input",
			placeholder: "Caminho local da pasta, .polyctf.zip ou .tar.gz",
		});
		const impBtn = button("Importar por caminho", "btn-ghost", async () => {
			const src = (srcInput.value || "").trim();
			if (!src) {
				impSlot.textContent = "Informe o caminho local do pacote.";
				return;
			}
			impBtn.disabled = true;
			impSlot.textContent = "Validando pacote declarativo (sem execução no host)...";
			try {
				const res = await apiPost("/api/packages/import", { source: src });
				await handleUploadSuccess(res, src);
				if (res.ok) srcInput.value = "";
			} catch (err) {
				impSlot.textContent = `Falha na importação: ${err.message || err}`;
			} finally {
				impBtn.disabled = false;
			}
		});

		const manualDetails = el("details", { class: "import-manual" }, [
			el("summary", null, "Ou informar caminho local manualmente"),
			box("div", { class: "actions-row" }, srcInput, impBtn),
		]);

		return box(
			"div",
			{ class: "card" },
			el("h2", null, "Importar Trilha ou Desafio"),
			el(
				"p",
				null,
				"Importa pacotes declarativos (.polyctf.zip, .tar.* ou pasta) com validação estrita e zero execução de código no host.",
			),
			box(
				"div",
				{ class: "import-picker-row" },
				pickFileBtn,
				pickDirBtn,
				fileInput,
				dirInput,
			),
			manualDetails,
			impSlot,
		);
	}

	function buildMaintenanceCard(currentVersion) {
		const { apiGet } = window.PolyAPI;
		const status = el("p", { class: "muted", role: "status", "aria-live": "polite" }, "");
		const run = async (btn, label, fn) => {
			btn.disabled = true;
			status.textContent = `${label}...`;
			try {
				const res = await fn();
				status.textContent = res && res.ok === false
					? (res.data && res.data.error) || "Falha na operação."
					: (res && (res.summary_pt || res.message || (res.data && (res.data.summary_pt || res.data.message)))) || "Concluído.";
			} catch (err) {
				status.textContent = `Erro: ${err.message || err}`;
			} finally {
				btn.disabled = false;
			}
		};
		const checkBtn = button("Verificar atualizações", "", () =>
			run(checkBtn, "Verificando atualizações", () => apiGet("/api/system/update-check")),
		);
		const updateBtn = button("Atualizar agora", "btn-primary", () =>
			run(updateBtn, "Aplicando atualização", () => apiPost("/api/system/update", {})),
		);
		const cleanBtn = button("Limpar cache e temporários", "", () =>
			run(cleanBtn, "Limpando temporários", () => apiPost("/api/system/clean", {})),
		);
		let armed = false;
		const distBtn = button("Restauração completa", "btn-warn", () => {
			if (!armed) {
				armed = true;
				distBtn.textContent = "Confirmar restauração?";
				status.textContent = "Clique novamente em 5s para confirmar a remoção de dados locais e progresso.";
				setTimeout(() => { armed = false; distBtn.textContent = "Restauração completa"; }, 5000);
				return;
			}
			armed = false;
			distBtn.textContent = "Restauração completa";
			run(distBtn, "Restaurando ambiente", () => apiPost("/api/system/distclean", { confirm: true }));
		});
		return box(
			"div",
			{ class: "card" },
			box("div", { class: "row-between wrap" }, el("h2", null, "Manutenção e Atualização"), currentVersion ? el("span", { class: "pill", title: "Versão atual do PolyCTF" }, `v${currentVersion}`) : null),
			box("div", { class: "actions-row" }, checkBtn, updateBtn, cleanBtn, distBtn),
			status,
		);
	}

	window.PolyOptionsImport = { buildImportCard, buildMaintenanceCard };
})();
