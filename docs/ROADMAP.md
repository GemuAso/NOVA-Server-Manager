# Hoja de ruta

## Etapa 0 — repositorio y detección
- [x] Estructura inicial.
- [x] Instalador preliminar de terminal.
- [x] Detección de distribución, versión, arquitectura e init.
- [x] Detección de capacidades opcionales.
- [ ] Validar en Ubuntu Server 24.04 limpio.
- [ ] Repetir diagnóstico en Mint 22.3 con la detección de escritorio actualizada.
- [x] Ejecutar diagnóstico preliminar en Linux Mint 22.3 x86_64 (2026-12-04); no equivale a certificar la instalación ni los módulos.

## Etapa 1 — base del instalador
- [ ] Definir runtime Python por plataforma.
- [ ] Manifiesto de dependencias y estrategia offline.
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
