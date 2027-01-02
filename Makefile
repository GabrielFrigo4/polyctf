.POSIX:
.SILENT:
# template:sync

MAKEFLAGS += --no-print-directory -s

# template:sync:local:start header
# ----------------------------------------------------------------
# Makefile: PolyCTF
# ----------------------------------------------------------------
# template:sync:local:end header

_PY_                 = python3
_PY_Windows_NT       = python
PYTHON              ?= $(_PY_$(OS))
PY                   = $(PYTHON) -B -X utf8
TASKS                = $(PY) .scripts/tasks
_MODE_WIN_           = PY
_MODE_WIN_UCRT64     = SH
_MODE_WIN_MSYS       = SH
_MODE_WIN_MINGW64    = SH
_MODE_WIN_MINGW32    = SH
_MODE_WIN_CLANG64    = SH
_MODE_WIN_CLANGARM64 = SH
_MODE_               = SH
_MODE_Windows_NT     = $(_MODE_WIN_$(MSYSTEM))
_MODE                = $(_MODE_$(OS))
_UI_SH               = sh .scripts/ui.sh
_UI_PY               = $(PY) .scripts/_ui.py
UI                  ?= $(_UI_$(_MODE))
_NL_SH               = printf '\n'
_NL_PY               = $(PY) -c "print()"
_NL                  = $(_NL_$(_MODE))
_DOC_SH              = if command -v $(PYTHON) > "/dev/null" 2>&1 && [ "$$($(TASKS) check-py 2> "/dev/null" || true)" = "ok" ]; then $(TASKS) doctest; else $(UI) info "Python 3.11+ ausente; pulando doctests."; fi
_DOC_PY              = $(PY) -c "import sys, subprocess; sys.exit(subprocess.call([sys.executable, '-B', '-X', 'utf8', '.scripts/tasks', 'doctest']) if sys.version_info >= (3, 11) else 0)"
DOCTEST_OPTIONAL     = $(_DOC_$(_MODE))

LOCAL_PHONY      =
ACTIONS_REPOS    = .
HOOKS_REPOS      = .
PRETTIER_REPOS   = .
CLEAN_ARGS       =
CLEAN_SUBDIRS    =
FORMAT_DEPS      =

# template:sync:local:start vars
APP             ?= PolyCTF
VERSION         != $(PY) -c "from pathlib import Path; p = Path('VERSION'); print(p.read_text(encoding='utf-8').strip() if p.exists() else '0.1.0-dev')"
CLEAN_ARGS       = --dir bin --dir build --dir dist
LOCAL_PHONY      = dev doctor play web status stop build check test audit ci distclean
# template:sync:local:end vars

.PHONY: help hooks format prettier lint lint-format doctest clean actions actions-audit actions-logs actions-logs-all actions-rerun actions-cancel $(LOCAL_PHONY)

### ================================
### HELP & DOCUMENTATION
### ================================
# template:sync:local:start help
help:
	$(UI) help-header "$(APP) - Catalogo Canonico de Comandos" "(v$(VERSION))"
	$(UI) help-sec "Setup & Ganchos:"
	$(UI) help-cmd "hooks"            "Configura e aplica permissoes canonicas em .githooks"
	$(UI) help-sec "Ciclo de Desenvolvimento:"
	$(UI) help-cmd "doctor"           "Diagnostica QEMU, acelerador de hardware e ferramentas locais"
	$(UI) help-cmd "play"             "Inicia a Web UI em segundo plano e abre o navegador"
	$(UI) help-cmd "web"              "Inicia a Web UI local do PolyCTF em 127.0.0.1:7331"
	$(UI) help-cmd "dev"              "Alias para web (servidor local de desenvolvimento)"
	$(UI) help-cmd "status"           "Verifica se o servidor local da Web UI esta ativo"
	$(UI) help-cmd "stop"             "Encerra o servidor em segundo plano da Web UI"
	$(UI) help-cmd "build"            "Compila o alvo C11 da trilha piloto para validacao local"
	$(UI) help-sec "Qualidade & Validacao:"
	$(UI) help-cmd "check"            "Valida sintaxe shell, Python e compilacao da trilha piloto"
	$(UI) help-cmd "test"             "Executa a suite automatizada de testes locais"
	$(UI) help-cmd "doctest"          "Executa doctests Python filtrados via AST"
	$(UI) help-cmd "audit"            "Executa a suite canonica de auditoria estatica"
	$(UI) help-cmd "format"           "Formata codigo-fonte e documentacoes"
	$(UI) help-cmd "prettier"         "Formata arquivos suportados com Prettier"
	$(UI) help-cmd "lint"             "Valida formatacao com Prettier sem modificar arquivos"
	$(UI) help-cmd "lint-format"      "Alias para lint (verificacao Prettier)"
	$(UI) help-cmd "ci"               "Executa pipeline local completa (check test audit lint)"
	$(UI) help-sec "CI/CD & GitHub Actions:"
	$(UI) help-cmd "actions"          "Resumo enxuto dos ultimos runs de CI/CD (via gh)"
	$(UI) help-cmd "actions-audit"    "Auditoria estruturada de CI/CD (jobs, falhas e sinais)"
	$(UI) help-cmd "actions-logs"     "Exibe logs de falha dos ultimos runs (via gh)"
	$(UI) help-cmd "actions-logs-all" "Exibe log completo de todos os ultimos runs (via gh)"
	$(UI) help-cmd "actions-rerun"    "Re-executa apenas jobs falhos/cancelados"
	$(UI) help-cmd "actions-cancel"   "Cancela todos os runs ativos/travados"
	$(UI) help-sec "Manutencao & Limpeza:"
	$(UI) help-cmd "clean"            "Remove artefatos de build, caches e ambientes virtuais (.venv)"
	$(UI) help-cmd "distclean"        "Alias para clean (limpeza completa de artefatos locais)"
	$(UI) blank
# template:sync:local:end help

### ================================
### SHARED TASKS & HOOKS
### ================================
hooks:
	$(TASKS) hooks $(HOOKS_REPOS)

doctest:
	$(TASKS) doctest

format: $(FORMAT_DEPS) prettier

prettier:
	$(TASKS) prettier $(PRETTIER_REPOS)

lint:
	$(TASKS) prettier --check $(PRETTIER_REPOS)

lint-format: lint

clean:
	$(PY) -c "from pathlib import Path; import subprocess; [subprocess.run([r'$(MAKE)', 'clean'], cwd=d, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for d in '$(CLEAN_SUBDIRS)'.split() if (Path(d) / 'Makefile').exists()]"
	$(TASKS) clean $(CLEAN_ARGS)

### ================================
### GITHUB ACTIONS CLI
### ================================
actions:
	$(TASKS) actions summary $(ACTIONS_REPOS)

actions-audit:
	$(TASKS) actions audit $(ACTIONS_REPOS)

actions-logs:
	$(TASKS) actions logs-failed $(ACTIONS_REPOS)

actions-logs-all:
	$(TASKS) actions logs-all $(ACTIONS_REPOS)

actions-rerun:
	$(TASKS) actions rerun $(ACTIONS_REPOS)

actions-cancel:
	$(TASKS) actions cancel $(ACTIONS_REPOS)

# template:sync:local:start local
### ================================
### BUILD & RUN
### ================================
doctor:
	$(PY) -m polyctf doctor

play:
	$(PY) -m polyctf play

web:
	$(PY) -m polyctf web

dev: web

status:
	$(PY) -m polyctf web --status

stop:
	$(PY) -m polyctf web --stop

build:
	$(UI) step "Compilando alvo C11 de verificacao (tracks/pilot-01/level3_bin)..."
	$(PY) -c "import pathlib, shutil, subprocess, sys; pathlib.Path('bin').mkdir(parents=True, exist_ok=True); cc = shutil.which('cc') or shutil.which('gcc'); out = 'bin/meridian_svc.exe' if sys.platform == 'win32' else 'bin/meridian_svc'; (subprocess.run([cc, '-std=c11', '-O0', '-Wall', '-Wextra', '-o', out, 'tracks/pilot-01/level3_bin/meridian_svc.c'], check=True), print('  OK Alvo compilado em ' + out)) if cc else print('  INFO Compilador C ausente; pulando compilacao de meridian_svc.')"

### ================================
### QUALITY & TESTING
### ================================
check:
	$(UI) step "Validando sintaxe shell e bytecode Python..."
	$(PY) -c "import os, pathlib, shutil, subprocess, sys; sh = shutil.which('sh'); skip = {'.git', '.venv', 'node_modules'}; sh_files = [str(p) for p in pathlib.Path('.').rglob('*.sh') if not (skip & set(p.parts))] if sh else []; [subprocess.run([sh, '-n', f], check=True) for f in sh_files]"
	$(PY) -c "import ast, pathlib; [ast.parse(p.read_text(encoding='utf-8'), str(p)) for d in ('polyctf', 'tests', 'tracks') if pathlib.Path(d).exists() for p in pathlib.Path(d).rglob('*.py')]"
	$(UI) ok "Validacao estatica aprovada"

test:
	$(UI) step "Executando suite de testes PolyCTF..."
	$(PY) -c "import pathlib, subprocess, sys; raise SystemExit(subprocess.call([sys.executable, '-B', '-X', 'utf8', '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_*.py', '-v']) if pathlib.Path('tests').is_dir() and sys.version_info >= (3, 11) else 0)"
	$(PY) -c "import subprocess, sys; sys.exit(subprocess.call([sys.executable, '-B', '-X', 'utf8', '.scripts/tasks', 'doctest'])) if sys.version_info >= (3, 11) else print('  INFO Python 3.11+ ausente; pulando doctests.')"
	$(UI) ok "Todos os testes aprovados"

audit:
	$(TASKS) audit

distclean: clean

ci: check test audit lint
	$(UI) ok "Pipeline local aprovada com 100% de sucesso"
# template:sync:local:end local
