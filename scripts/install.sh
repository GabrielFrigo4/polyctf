#!/usr/bin/env sh
set -eu

SCRIPT_DIR=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
INSTALL_PY="$SCRIPT_DIR/install.py"

if [ ! -f "$INSTALL_PY" ]; then
	printf '%s\n' "Erro: scripts/install.py nao encontrado em $SCRIPT_DIR" >&2
	exit 1
fi

is_supported_python() {
	"$1" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' >"/dev/null" 2>&1
}

PY=""
for _cand in python3 python3.14 python3.13 python3.12 python3.11 python; do
	if command -v "$_cand" >"/dev/null" 2>&1; then
		if is_supported_python "$_cand"; then
			PY="$_cand"
			break
		fi
	fi
done

if [ -z "$PY" ]; then
	printf '%s\n' "Erro: Python 3.11+ nao encontrado no PATH." >&2
	printf '%s\n' "Instale python3 (>= 3.11) pelo gerenciador de pacotes do seu sistema e tente novamente." >&2
	exit 1
fi

exec "$PY" -B "$INSTALL_PY" "$@"
