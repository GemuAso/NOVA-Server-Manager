#!/usr/bin/env bash
# Read-only preflight. Does not install packages or change system settings.
set -Eeuo pipefail

[[ -r /etc/os-release ]] || { echo "ERROR: no se puede leer /etc/os-release." >&2; exit 1; }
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
  if command -v "$candidate" >/dev/null 2>&1; then
    PYTHON_BIN="$candidate"
    break
  fi
done
PYTHON_VERSION="not-found"
PYTHON_OK="no"
if [[ -n "$PYTHON_BIN" ]]; then
  PYTHON_VERSION="$("$PYTHON_BIN" -c 'import sys; print(".".join(map(str, sys.version_info[:3])))' 2>/dev/null || echo unknown)"
  if "$PYTHON_BIN" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
    PYTHON_OK="yes"
  fi
fi

has_command() {
  if command -v "$1" >/dev/null 2>&1; then
    printf available
  else
    printf not-found
  fi
}

# Explicit conditionals prevent unsupported releases from tripping errexit.
TARGET_MATCH="no"
case "${ID:-}" in
  ubuntu)
    if [[ "${VERSION_ID:-}" == "24.04" ]]; then TARGET_MATCH="yes"; fi
    ;;
  linuxmint)
    if [[ "${VERSION_ID:-}" == 22* ]]; then TARGET_MATCH="yes"; fi
    ;;
esac

ARCH_OK="no"
case "$ARCH" in
  x86_64|aarch64|arm64) ARCH_OK="yes" ;;
esac

# Desktop detection is informational only. It never changes the host.
# A missing metapackage does not prove that no desktop is installed.
DESKTOP_INSTALLED="unknown"
if command -v dpkg-query >/dev/null 2>&1; then
  if dpkg-query -W -f='${binary:Package}\n' 2>/dev/null \
      | grep -Eq '^(ubuntu-desktop(-minimal)?|mint-meta-(cinnamon|mate|xfce)|task-gnome-desktop|kde-plasma-desktop|xfce4-session|cinnamon-session|mate-session-manager|gnome-session|plasma-workspace)(:[^ ]+)?

GRAPHICAL_SESSION="no"
if [[ -n "${XDG_CURRENT_DESKTOP:-}${DESKTOP_SESSION:-}${WAYLAND_DISPLAY:-}${DISPLAY:-}" ]]; then
  GRAPHICAL_SESSION="yes"
fi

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
printf 'Escritorio instalado : %s\n' "$DESKTOP_INSTALLED"
printf 'Sesión gráfica actual: %s\n' "$GRAPHICAL_SESSION"

printf '\nCapacidades opcionales\n'
printf '  NetworkManager : %s\n' "$(has_command nmcli)"
printf '  Netplan        : %s\n' "$(has_command netplan)"
printf '  Docker         : %s\n' "$(has_command docker)"
printf '  Tailscale      : %s\n' "$(has_command tailscale)"
printf '  nftables       : %s\n' "$(has_command nft)"
printf '  iproute2       : %s\n' "$(has_command ip)"
printf '  Git            : %s\n' "$(has_command git)"

printf '\nEvaluación preliminar\n'
if [[ "$TARGET_MATCH" == "yes" ]]; then
  echo "  Plataforma: coincide con objetivos iniciales."
else
  echo "  Plataforma: fuera de la matriz inicial."
fi
if [[ "$ARCH_OK" == "yes" ]]; then
  echo "  Arquitectura: contemplada inicialmente."
else
  echo "  Arquitectura: requiere validación."
fi
if [[ "$INIT" == "systemd" ]]; then
  echo "  systemd: disponible."
else
  echo "  systemd: no detectado (requisito inicial)."
fi
if [[ "$PYTHON_OK" == "yes" ]]; then
  echo "  Python >= 3.10: disponible."
else
  echo "  Python >= 3.10: no disponible; se resolverá en instalación."
fi
if [[ "$DESKTOP_INSTALLED" == "yes" ]]; then
  echo "  Perfil: se detectaron componentes de escritorio; NOVA no los requiere."
elif [[ "$DESKTOP_INSTALLED" == "no" ]]; then
  echo "  Perfil: no se detectó un entorno de escritorio instalado."
else
  echo "  Perfil: no fue posible determinar si hay escritorio instalado."
fi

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
; then
    DESKTOP_INSTALLED="yes"
  fi
fi
if [[ "$DESKTOP_INSTALLED" != "yes" ]]; then
  if find /usr/share/xsessions /usr/share/wayland-sessions -maxdepth 1 -type f -name '*.desktop' -print -quit 2>/dev/null | grep -q .; then
    DESKTOP_INSTALLED="yes"
  fi
fi

GRAPHICAL_SESSION="no"
if [[ -n "${XDG_CURRENT_DESKTOP:-}${DESKTOP_SESSION:-}${WAYLAND_DISPLAY:-}${DISPLAY:-}" ]]; then
  GRAPHICAL_SESSION="yes"
fi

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
printf 'Escritorio instalado : %s\n' "$DESKTOP_INSTALLED"
printf 'Sesión gráfica actual: %s\n' "$GRAPHICAL_SESSION"

printf '\nCapacidades opcionales\n'
printf '  NetworkManager : %s\n' "$(has_command nmcli)"
printf '  Netplan        : %s\n' "$(has_command netplan)"
printf '  Docker         : %s\n' "$(has_command docker)"
printf '  Tailscale      : %s\n' "$(has_command tailscale)"
printf '  nftables       : %s\n' "$(has_command nft)"
printf '  iproute2       : %s\n' "$(has_command ip)"
printf '  Git            : %s\n' "$(has_command git)"

printf '\nEvaluación preliminar\n'
if [[ "$TARGET_MATCH" == "yes" ]]; then
  echo "  Plataforma: coincide con objetivos iniciales."
else
  echo "  Plataforma: fuera de la matriz inicial."
fi
if [[ "$ARCH_OK" == "yes" ]]; then
  echo "  Arquitectura: contemplada inicialmente."
else
  echo "  Arquitectura: requiere validación."
fi
if [[ "$INIT" == "systemd" ]]; then
  echo "  systemd: disponible."
else
  echo "  systemd: no detectado (requisito inicial)."
fi
if [[ "$PYTHON_OK" == "yes" ]]; then
  echo "  Python >= 3.10: disponible."
else
  echo "  Python >= 3.10: no disponible; se resolverá en instalación."
fi
if [[ "$DESKTOP_INSTALLED" == "yes" ]]; then
  echo "  Perfil: se detectaron componentes de escritorio; NOVA no los requiere."
elif [[ "$DESKTOP_INSTALLED" == "no" ]]; then
  echo "  Perfil: no se detectó un entorno de escritorio instalado."
else
  echo "  Perfil: no fue posible determinar si hay escritorio instalado."
fi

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
