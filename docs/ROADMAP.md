# Hoja de ruta

## Etapa 0 — repositorio y detección
- [x] Estructura inicial.
- [x] Instalador preliminar de terminal.
- [x] Detección de distribución, versión, arquitectura e init.
- [x] Detección de capacidades opcionales.
- [ ] Validar en Ubuntu Server 24.04 limpio.
- [ ] Validar en Linux Mint 22.x.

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
