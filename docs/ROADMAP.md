# Hoja de ruta

## Etapa 0 — repositorio y detección
- [x] Eliminar del preflight la búsqueda, ejecución y requisito de Python del host (2026-12-04).
- [x] Validar sintaxis Bash y ejecutar el preflight con `PATH` sin Python en contenedor de prueba (2026-12-04): PASS para la independencia de Python; el diagnóstico global quedó BLOCKED por ausencia de systemd en ese contenedor.
- [x] Repetir la prueba en Linux Mint 22.3 x86_64 con systemd activo y Python fuera de `PATH` (2026-12-04): PASS, código 0; detectó desktop instalado y sesión SSH no gráfica.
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

## Etapa 1 — paquete Debian y distribución APT (arquitectura aprobada 2026-12-04)

**Decisión vigente:** sustituye el diseño anterior de paquete autónomo .tar.gz, bootstrap independiente y distribución exclusiva por GitHub Releases. Se conserva el historial y los resultados previos, pero no se trasladan como PASS de la nueva arquitectura.

- [x] Aprobar paquete Debian .deb como unidad de instalación.
- [x] Aprobar APT como canal online: repositorio estático firmado alojado en GitHub Pages del repositorio actual.
- [x] Aprobar instalación offline: mismo paquete .deb firmado más bundle completo de dependencias del sistema para cada plataforma/base y arquitectura.
- [x] Mantener runtime privado CPython 3.12.16 y dependencias Python dentro del paquete NOVA.
- [x] Crear especificaciones de repositorio APT, paquete Debian y seguridad GitHub.
- [ ] Definir clave OpenPGP APT, custodia, rotación, revocación y recuperación.
- [ ] Definir matriz de paquetes: Ubuntu Server 24.04 / Linux Mint 22.x y amd64 / arm64; confirmar compatibilidad real por pruebas.
- [ ] Implementar construcción reproducible del .deb y scripts Debian idempotentes.
- [ ] Declarar dependencias del sistema y construir bundle offline completo, con inventario y hashes.
- [ ] Implementar repositorio APT (pool, Packages, Release, InRelease) y verificar firma/hashes con APT.
- [ ] Configurar GitHub Pages y publicación desde workflow protegido.
- [ ] Endurecer repositorio: protección de rama, reglas de tags, permisos mínimos Actions, acciones fijadas por SHA y entornos protegidos.
- [ ] Implementar instalación mediante sudo apt install nova-server-manager, actualización y eliminación.
- [ ] Implementar instalación/actualización offline sin WAN, con verificación previa de firma y dependencias.
- [ ] Probar actualización entre versiones, rollback documentado y preservación de datos/configuración.
- [ ] Validar primero Mint 22.3 x86_64; después Ubuntu Server 24.04 headless y ARM64 con pruebas independientes.

**Registro heredado:** la validación estricta de hashes de 14 wheels (PASS, Mint 22.3 x86_64 / CPython 3.12) sigue siendo válida para ese conjunto Python y puede reutilizarse dentro del .deb. No valida el paquete Debian, dependencias del sistema, firma APT ni instalación offline completa. La prueba de concepto OpenSSL continúa BLOCKED en su alcance original y queda supersedida como mecanismo de distribución; no se reintentará ni integrará sin una nueva decisión.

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


### Plan de prueba en caliente — primer objetivo de validación

- [x] Seleccionar Linux Mint 22.3 x86_64 físico como primer entorno disponible de prueba (2026-12-04); decisión de estrategia, no resultado de compatibilidad del paquete.
- [x] Definir prueba en caliente por fases con salvaguardas y reversión en `LIVE_SERVER_TEST_PLAN.md`.
- [ ] Inspeccionar y diseñar el paquete mínimo sin modificar el servidor.
- [ ] Construir `.deb` amd64 fuera del servidor y validar contenido/scripts/dependencias.
- [ ] Obtener autorización y realizar inventario de solo lectura del servidor funcional.
- [ ] Simular APT y revisar impacto; no permitir cambios ajenos a NOVA.
- [ ] Obtener autorización específica e instalar el `.deb` local.
- [ ] Validar servicio local en loopback y no interferencia con servicios existentes.
- [ ] Obtener autorización para retirar el paquete o documentar la decisión de conservarlo.
- [ ] Repetir comprobaciones de no interferencia y registrar resultado.

No se considera iniciada la prueba por el hecho de haber aprobado el plan. Cada fase es una puerta de autorización y aceptación independiente.
