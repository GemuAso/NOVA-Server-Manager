# NOVA Server Manager

Administrador modular de servidores Linux, instalable desde terminal y sin entorno gráfico.

## Plataformas objetivo iniciales
- Ubuntu Server 24.04 LTS
- Linux Mint 22.x

La detección puede reconocer otros sistemas, pero eso no implica compatibilidad certificada.

## Runtime y distribución
- NOVA proporciona y administra su propio runtime privado CPython 3.11 o superior.
- No requiere Python ni pip preinstalados y no modifica el Python del sistema.
- La distribución se publicará en GitHub Releases como paquetes autónomos por plataforma/base y arquitectura.
- El mismo paquete podrá descargarse desde GitHub o instalarse desde un archivo local, sin APT, PyPI ni otro repositorio de paquetes.
- El runtime y la aplicación se instalarán bajo el árbol propio de NOVA (por ejemplo, `/opt/nova`), no en las bibliotecas globales del sistema.
- Los paquetes online y offline contendrán los mismos componentes y producirán la misma instalación.

## Dependencias Python
- Manifiesto inicial: `requirements.txt`.
- FastAPI y Uvicorn están fijados a versiones concretas.
- SQLite utiliza `sqlite3`, incluido en Python; no requiere paquete externo.
- `requirements-lock.txt` fija versiones y SHA-256 de los 14 wheels obtenidos para CPython 3.12 / Linux x86_64; no es todavía un lock multiplataforma.
- La instalación desde wheelhouse local sin índices pasó en una prueba temporal; queda pendiente ejecutar y validar el modo estricto `--require-hashes`, incluida una prueba negativa con un wheel alterado.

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


## Contexto para asistentes de IA y continuidad del proyecto

- `AGENTS.md`: instrucciones que debe seguir un asistente de IA al trabajar en este repositorio.
- `docs/PROJECT_CONTEXT.md`: contexto maestro, decisiones aprobadas, arquitectura prevista, estado real, criterios de aceptación y guía para retomar el trabajo.
- `docs/ROADMAP.md`: etapas y tareas pendientes.
- `docs/INSTALLER_DESIGN.md`: criterios específicos del instalador.
- `docs/DOCUMENTATION_STANDARDS.md`: cuándo actualizar documentación, cómo registrar pruebas y estándares para cambios y continuidad de IA.

Antes de continuar el desarrollo en una sesión nueva, leer `AGENTS.md` y `docs/PROJECT_CONTEXT.md`. Después contrastar lo documentado con el código, el historial y las pruebas reales.
