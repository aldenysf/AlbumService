#!/usr/bin/env bash
# Launcher para macOS / Linux (zsh o bash)
set -euo pipefail
cd "$(dirname "$0")"

pick_python() {
  local candidate
  for candidate in python3.12 python3.13 python3.11 python3; do
    if command -v "$candidate" >/dev/null 2>&1; then
      local ver
      ver="$("$candidate" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
      # Python 3.14 rompe pygame.font en varios builds de macOS.
      if [[ "$ver" == "3.14" ]]; then
        continue
      fi
      echo "$candidate"
      return 0
    fi
  done
  echo "python3"
}

PYTHON_BIN="$(pick_python)"
PY_VER="$("$PYTHON_BIN" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"

if [[ "$PY_VER" == "3.14" ]]; then
  echo "Error: Python 3.14 no es compatible de forma fiable con pygame en Mac." >&2
  echo "Instala Python 3.12 y vuelve a correr:" >&2
  echo "  brew install python@3.12" >&2
  echo "  rm -rf .venv" >&2
  echo "  /opt/homebrew/bin/python3.12 -m venv .venv" >&2
  echo "  ./run.sh --device BlackHole" >&2
  exit 1
fi

NEED_RECREATE=0
if [[ ! -x .venv/bin/python ]]; then
  NEED_RECREATE=1
else
  VENV_VER="$(.venv/bin/python -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")' 2>/dev/null || echo broken)"
  if [[ "$VENV_VER" == "3.14" || "$VENV_VER" == "broken" ]]; then
    echo "Recreando .venv (tenías Python $VENV_VER; se usará $PYTHON_BIN $PY_VER)..."
    rm -rf .venv
    NEED_RECREATE=1
  fi
fi

if [[ "$NEED_RECREATE" -eq 1 ]]; then
  "$PYTHON_BIN" -m venv .venv
  .venv/bin/python -m pip install --upgrade pip
  # Quitar pygame clásico si quedó instalado; usar pygame-ce.
  .venv/bin/pip uninstall -y pygame pygame-ce >/dev/null 2>&1 || true
  .venv/bin/pip install -r requirements.txt
fi

exec .venv/bin/python main.py "$@"
