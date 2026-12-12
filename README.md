# NOVA Server Manager

Administrador modular de servidores Linux, instalable desde terminal y sin entorno gráfico.

## Plataformas objetivo iniciales
- Ubuntu Server 24.04 LTS
- Linux Mint 22.x

La detección puede reconocer otros sistemas, pero eso no implica compatibilidad certificada.

## Runtime y distribución
- NOVA proporciona y administra su propio runtime privado CPython 3.12.16 (Python Build Standalone) para el primer paquete.
- No requiere Python ni pip preinstalados; el preflight no busca ni ejecuta Python del sistema y nunca lo modifica.
- La autenticidad del paquete requerirá firma digital obligatoria y SHA-256.
- La distribución se publicará en GitHub Releases como paquetes autónomos por plataforma/base y arquitectura.
- El mismo paquete podrá descargarse desde GitHub o instalarse desde un archivo local, sin APT, PyPI ni otro repositorio de paquetes.
- El runtime y la aplicación se instalarán bajo el árbol propio de NOVA (por ejemplo, `/opt/nova`), no en las bibliotecas globales del sistema.
- Los paquetes online y offline contendrán los mismos componentes y producirán la misma instalación.
- El usuario no instalará OpenSSL, curl/wget, extractores ni otras herramientas auxiliares para NOVA: el bootstrap las incluirá y ejecutará temporalmente; no se instalarán globalmente ni serán dependencias de ejecución.
- La firma del manifiesto se verificará antes de extraer o ejecutar el paquete. La autenticidad inicial del bootstrap, especialmente offline, tiene un procedimiento propio pendiente de cerrar.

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


## Contexto para asistentes de IA y continuidad del proyecto

- `AGENTS.md`: instrucciones que debe seguir un asistente de IA al trabajar en este repositorio.
- `docs/PROJECT_CONTEXT.md`: contexto maestro, decisiones aprobadas, arquitectura prevista, estado real, criterios de aceptación y guía para retomar el trabajo.
- `docs/ROADMAP.md`: etapas y tareas pendientes.
- `docs/INSTALLER_DESIGN.md`: criterios específicos del instalador.
- `docs/DOCUMENTATION_STANDARDS.md`: cuándo actualizar documentación, cómo registrar pruebas y estándares para cambios y continuidad de IA.
- `docs/BOOTSTRAP_AND_PACKAGE_FORMAT.md`: diseño de confianza, bootstrap, manifiesto, firma, integridad y extracción segura.

Antes de continuar el desarrollo en una sesión nueva, leer `AGENTS.md` y `docs/PROJECT_CONTEXT.md`. Después contrastar lo documentado con el código, el historial y las pruebas reales.


## Modo de desarrollo nativo (experimental)

NOVA dispone de un primer dashboard/API de monitorización read-only para desarrollo. Consulta el sistema Linux, interfaces/rutas, servicios systemd activos y Docker sin ejecutar operaciones de modificación. Se ejecuta como usuario normal, dentro de un entorno virtual local, y escucha solo en loopback.

Consulta [docs/DEV_MODE.md](docs/DEV_MODE.md) antes de utilizarlo. Este modo no es el instalador de producción, no crea servicios systemd y no debe exponerse directamente a la LAN o Internet.
