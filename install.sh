#!/usr/bin/env bash
# NOVA preliminary installer entry point. Stage 0 is read-only.
set -Eeuo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
DETECTOR="${SCRIPT_DIR}/installer/detect_system.sh"

usage() {
  cat <<'EOF'
NOVA Server Manager — instalador preliminar
Uso:
  ./install.sh --check     Detecta el sistema (solo lectura)
  ./install.sh --help      Muestra esta ayuda
Esta etapa no instala ni modifica componentes del sistema.
EOF
}

case "${1:---check}" in
  --check)
    [[ -f "$DETECTOR" ]] || { echo "ERROR: falta installer/detect_system.sh" >&2; exit 1; }
    exec bash "$DETECTOR"
    ;;
  --help|-h) usage ;;
  *) echo "Opción no reconocida: $1" >&2; usage >&2; exit 2 ;;
esac
