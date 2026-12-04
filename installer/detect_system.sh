#!/usr/bin/env bash
# Read-only preflight. Does not install packages or change system settings.
set -Eeuo pipefail
[[ -r /etc/os-release ]] || { echo "ERROR: no se puede leer /etc/os-release."; exit 1; }
# shellcheck disable=SC1091
. /etc/os-release

ARCH="$(uname -m 2>/dev/null || echo unknown)"
KERNEL="$(uname -r 2>/dev/null || echo unknown)"
INIT="unknown"
if command -v systemctl >/dev/null 2>&1 && [[ -d /run/systemd/system ]]; then
  INIT="systemd"
elif [[ -d /run/openrc ]]; then
  INIT="openrc"
fi

PYTHON_BIN=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1; then PYTHON_BIN="$candidate"; break; fi
done
PYTHON_VERSION="not-found"
PYTHON_OK="no"
if [[ -n "$PYTHON_BIN" ]]; then
  PYTHON_VERSION="$("$PYTHON_BIN" -c 'import sys; print(".".join(map(str, sys.version_info[:3])))' 2>/dev/null || echo unknown)"
  "$PYTHON_BIN" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null && PYTHON_OK="yes" || true
fi

has_command() { command -v "$1" >/dev/null 2>&1 && printf available || printf not-found; }

TARGET_MATCH="no"
case "${ID:-}" in
  ubuntu) [[ "${VERSION_ID:-}" == "24.04" ]] && TARGET_MATCH="yes" ;;
  linuxmint) [[ "${VERSION_ID:-}" == 22* ]] && TARGET_MATCH="yes" ;;
esac

ARCH_OK="no"
case "$ARCH" in x86_64|aarch64|arm64) ARCH_OK="yes" ;; esac

printf '\nNOVA Server Manager — detección del sistema\n'
printf '%s\n' '--------------------------------------------'
printf 'Distribución : %s\n' "${PRETTY_NAME:-${NAME:-unknown}}"
printf 'ID           : %s\n' "${ID:-unknown}"
printf 'ID_LIKE      : %s\n' "${ID_LIKE:-not-declared}"
printf 'Versión      : %s\n' "${VERSION_ID:-unknown}"
printf 'Arquitectura : %s\n' "$ARCH"
printf 'Kernel       : %s\n' "$KERNEL"
printf 'Init         : %s\n' "$INIT"
printf 'Python       : %s (%s)\n' "$PYTHON_VERSION" "${PYTHON_BIN:-not-found}"

printf '\nCapacidades opcionales\n'
printf '  NetworkManager : %s\n' "$(has_command nmcli)"
printf '  Netplan        : %s\n' "$(has_command netplan)"
printf '  Docker         : %s\n' "$(has_command docker)"
printf '  Tailscale      : %s\n' "$(has_command tailscale)"
printf '  nftables       : %s\n' "$(has_command nft)"
printf '  iproute2       : %s\n' "$(has_command ip)"
printf '  Git            : %s\n' "$(has_command git)"

printf '\nEvaluación preliminar\n'
[[ "$TARGET_MATCH" == "yes" ]] && echo "  Plataforma: coincide con objetivos iniciales." || echo "  Plataforma: fuera de la matriz inicial."
[[ "$ARCH_OK" == "yes" ]] && echo "  Arquitectura: contemplada inicialmente." || echo "  Arquitectura: requiere validación."
[[ "$INIT" == "systemd" ]] && echo "  systemd: disponible." || echo "  systemd: no detectado (requisito inicial)."
[[ "$PYTHON_OK" == "yes" ]] && echo "  Python >= 3.10: disponible." || echo "  Python >= 3.10: no disponible; se resolverá en instalación."

if [[ "$INIT" != "systemd" ]]; then
  echo
  echo "RESULTADO: BLOQUEADO — NOVA requiere systemd."
  exit 3
fi
if [[ "$ARCH_OK" != "yes" ]]; then
  echo
  echo "RESULTADO: REQUIERE VALIDACIÓN — arquitectura fuera de matriz."
  exit 4
fi
echo
echo "RESULTADO: diagnóstico completado. No se realizaron cambios."
