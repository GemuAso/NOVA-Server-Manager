# NOVA Server Manager

Administrador modular de servidores Linux, instalable desde terminal y sin entorno gráfico.

## Plataformas objetivo iniciales
- Ubuntu Server 24.04 LTS
- Linux Mint 22.x

La detección puede reconocer otros sistemas, pero eso no implica compatibilidad certificada.

## Estado
Versión 0.1.0-dev.1 — etapa de estructura y detección del sistema.

Esta etapa es de solo lectura: no instala paquetes, no crea usuarios, no registra servicios systemd y no modifica red, Docker, firewall ni servicios existentes.

## Diagnóstico
    chmod +x install.sh
    ./install.sh --check

No requiere sudo.

## Principios
- Sin dependencia de escritorio.
- Docker y Tailscale son opcionales.
- No depende del modelo de hardware.
- No modifica configuraciones existentes sin autorización.
- NOVA no será dependencia de los servicios que administra.
- El mismo instalador funcionará desde Git o desde un paquete de lanzamiento.

Licencia MIT. Consulta LICENSE.
