# Hoja de ruta

## Etapa 0 — repositorio y detección
- [x] Estructura inicial.
- [x] Instalador preliminar de terminal.
- [x] Detección de distribución, versión, arquitectura e init.
- [x] Detección de capacidades opcionales.
- [ ] Validar en Ubuntu Server 24.04 limpio.
- [x] Repetir diagnóstico en Mint 22.3 con la detección de escritorio corregida (2026-12-04): escritorio instalado detectado y sesión gráfica ausente en terminal SSH.
- [x] Ejecutar diagnóstico preliminar en Linux Mint 22.3 x86_64 (2026-12-04): PASS para preflight y distinción desktop/sesión; no certifica instalación ni módulos.

## Estándar de seguimiento

Aplicar [Estándares de documentación y continuidad](DOCUMENTATION_STANDARDS.md). Las pruebas parciales no cierran una etapa: registrar entorno, commit, comando, resultado y alcance; solo marcar validado al superar los criterios de aceptación de la etapa.

Nota de secuencia: por decisión aprobada, continuar primero el desarrollo y las pruebas en Linux Mint 22.3. La prueba en Ubuntu Server 24.04 headless se conserva como requisito de validación posterior y no bloquea el trabajo inmediato.

## Etapa 1 — base del instalador
- [x] Definir runtime mínimo: Python 3.11 o superior (decisión aprobada 2026-12-04).

- [x] Comprobar creación y aislamiento de un entorno virtual Python en Mint 22.3 (2026-12-04): PASS con Python 3.12.3 y pip 24.0; prueba temporal, sin cambios en el sistema.
- [x] Crear manifiesto inicial de dependencias directas con versiones fijadas: FastAPI 0.165.1 y Uvicorn 0.55.0 (2026-12-04).
- [x] Registrar las 14 versiones resueltas en `requirements-lock.txt` tras instalación temporal en Mint 22.3 x86_64 / Python 3.12.3 (2026-12-04); `pip check` PASS.
- [ ] Añadir hashes al lock y validar el conjunto en Python 3.11 y ARM64.
- [ ] Diseñar y probar adquisición/instalación offline por plataforma y arquitectura.
- [ ] Usuario de servicio sin privilegios.
- [ ] Directorios de aplicación, configuración y datos.
- [ ] Unidad systemd endurecida.
- [ ] Instalación idempotente y desinstalación segura.

## Etapa 2 — aplicación
- [ ] FastAPI.
- [ ] SQLite y migraciones.
- [ ] Alta segura del administrador inicial.
- [ ] Puerto configurable (8765 por defecto).

## Módulos posteriores
- [ ] Registro y descubrimiento Docker / Compose / systemd.
- [ ] Adaptadores NetworkManager / Netplan / systemd-networkd.
- [ ] Gestión Wi-Fi y Ethernet con rollback.
- [ ] Tailscale y firewall.
- [ ] Logs, respaldos, actualizaciones y rollback.
