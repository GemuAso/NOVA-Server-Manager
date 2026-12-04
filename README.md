# NOVA Server Manager

Administrador modular de servidores Linux, instalable desde terminal y sin entorno gráfico.

## Plataformas objetivo iniciales
- Ubuntu Server 24.04 LTS
- Linux Mint 22.x

La detección puede reconocer otros sistemas, pero eso no implica compatibilidad certificada.

## Runtime y distribución

- NOVA proporciona su runtime privado CPython 3.12.16 y sus dependencias Python; no requiere Python ni pip preinstalados y no modifica el Python del sistema.
- Canal online: repositorio APT firmado alojado como contenido estático en GitHub Pages. La instalación y actualización se realizarán con APT, por ejemplo: `sudo apt install nova-server-manager`.
- Canal offline: paquete `.deb` local y conjunto completo de dependencias Debian para la distribución/base y arquitectura objetivo. Debe permitir instalar, actualizar y desinstalar sin acceso WAN.
- El paquete incluirá aplicación, runtime privado, dependencias Python, unidad systemd, metadatos y licencias. Las bibliotecas del sistema se declararán como dependencias Debian y se incluirán en el conjunto offline cuando no estén garantizadas en el host.
- La cadena APT utilizará una clave OpenPGP dedicada, `Signed-By`, metadatos `InRelease` firmados y hashes de índices/paquetes. No se utilizará `trusted=yes`.
- La clave privada de firma no se almacenará en el repositorio, en el servidor AMD ni en artefactos públicos. La firma/publicación requiere un proceso protegido y auditable.
- El mismo `.deb` firmado se utilizará desde APT y desde el medio offline.

## Dependencias Python
- Manifiesto inicial: `requirements.txt`.
- FastAPI y Uvicorn están fijados a versiones concretas.
- SQLite utiliza `sqlite3`, incluido en Python; no requiere paquete externo.
- `requirements-lock.txt` fija versiones y SHA-256 de los 14 wheels obtenidos para CPython 3.12 / Linux x86_64; no es todavía un lock multiplataforma.
- **Validación de hashes: PASS (2026-12-04)** en Linux Mint 22.3 x86_64 con CPython privado 3.12.16: pip descargó los 14 wheels con `--require-hashes`, los instaló desde wheelhouse local con `--no-index --require-hashes`, `pip check` e importaciones pasaron, y pip rechazó un wheel alterado por discrepancia de hash.
- La descarga inicial utilizó la caché de pip y tuvo conexión disponible; la prueba valida instalación local sin índices, no aislamiento físico de red ni el paquete NOVA completo.
- Python 3.11, ARM64/aarch64 y Ubuntu Server 24.04 siguen pendientes de validación.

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
- `install.sh` se usa durante desarrollo/preflight; los releases utilizarán un bootstrap autónomo con herramientas de verificación y transporte incluidas.

Licencia MIT. Consulta LICENSE.



## Primera prueba de instalación

La primera prueba integral del paquete Debian se planifica en caliente sobre un servidor físico funcional con Linux Mint 22.3 x86_64. Se realizará por fases, con inventario de solo lectura, evaluación de impacto, instalación local controlada, verificación de no interferencia y reversión. No se ha instalado NOVA ni se ha autorizado modificar el servidor. Consulta [Plan de prueba en caliente](docs/LIVE_SERVER_TEST_PLAN.md).

## Contexto para asistentes de IA y continuidad del proyecto

- `AGENTS.md`: instrucciones que debe seguir un asistente de IA al trabajar en este repositorio.
- `docs/PROJECT_CONTEXT.md`: contexto maestro, decisiones aprobadas, arquitectura prevista, estado real, criterios de aceptación y guía para retomar el trabajo.
- `docs/ROADMAP.md`: etapas y tareas pendientes.
- `docs/INSTALLER_DESIGN.md`: criterios específicos del instalador.
- `docs/DOCUMENTATION_STANDARDS.md`: cuándo actualizar documentación, cómo registrar pruebas y estándares para cambios y continuidad de IA.
- `docs/APT_REPOSITORY_DESIGN.md`, `docs/DEBIAN_PACKAGE_DESIGN.md` y `docs/GITHUB_SECURITY.md`: distribución APT, paquetes Debian, canal offline y controles del repositorio.

Antes de continuar el desarrollo en una sesión nueva, leer `AGENTS.md` y `docs/PROJECT_CONTEXT.md`. Después contrastar lo documentado con el código, el historial y las pruebas reales.
