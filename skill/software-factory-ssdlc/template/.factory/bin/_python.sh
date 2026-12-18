# Encuentra un Python 3.10 o superior: python3 (macOS, Linux), python o el
# lanzador py de Windows. Se puede forzar con FACTORY_PYTHON, por ejemplo
# FACTORY_PYTHON="py -3.12". Lo usan los lanzadores de esta carpeta.
FACTORY_LIB="$(cd "$(dirname "${BASH_SOURCE[0]}")/../lib" && { pwd -W 2>/dev/null || pwd; })"
FACTORY_PY=()
if [ -n "${FACTORY_PYTHON:-}" ]; then
  read -r -a FACTORY_PY <<< "$FACTORY_PYTHON"
else
  for cand in "python3" "python" "py -3"; do
    read -r -a try <<< "$cand"
    if command -v "${try[0]}" >/dev/null 2>&1 \
       && "${try[@]}" -c 'import sys; sys.exit(sys.version_info < (3, 10))' >/dev/null 2>&1; then
      FACTORY_PY=("${try[@]}")
      break
    fi
  done
fi
if [ ${#FACTORY_PY[@]} -eq 0 ]; then
  echo "factory: no encuentro Python 3.10 o superior (probé python3, python y py -3). Instálalo o define FACTORY_PYTHON." >&2
  exit 1
fi
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1
