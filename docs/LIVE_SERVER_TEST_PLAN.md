# Plan de prueba en caliente — servidor AMD funcional

> **Estado: APROBADO COMO PLAN; NO EJECUTADO.** Este documento autoriza la preparación documental y técnica del plan, no autoriza comandos en el servidor, instalación de paquetes, cambios de configuración ni reinicios.

## 1. Objetivo y alcance

La primera prueba integral de instalación del paquete Debian de NOVA se realizará sobre el servidor físico funcional con Linux Mint 22.3 x86_64 (amd64), porque es el único entorno de prueba disponible inicialmente. No se exige una VM para comenzar.

Se trata de una prueba controlada en caliente: el servidor continuará prestando sus servicios habituales. La prioridad es demostrar que NOVA puede instalarse, iniciar, responder localmente y desinstalarse sin afectar servicios, datos ni conectividad preexistentes.

**Alcance inicial previsto:** una versión de desarrollo del paquete `.deb`, arquitectura amd64, instalación local desde un archivo previamente construido y revisado. No se configurará aún el repositorio APT público, GitHub Pages, claves de firma de producción ni instalación offline completa. La primera prueba tampoco certificará Ubuntu Server 24.04, ARM64 ni otros equipos Mint.

## 2. Principios de protección del servidor

1. No detener, reiniciar, actualizar, recrear ni reconfigurar Jellyfin, GameAP, Docker, Tailscale, SSH, red, firewall ni otros servicios existentes.
2. No ejecutar `apt upgrade`, `full-upgrade`, `autoremove`, `dist-upgrade` ni actualizaciones generales.
3. No instalar herramientas de compilación ni dependencias de desarrollo en el servidor funcional. Construir el paquete en CI o en un entorno de construcción aislado.
4. No cambiar IP, rutas, DNS, interfaces, reglas UFW/nftables, puertos de Docker ni configuración del router.
5. No reiniciar el servidor ni cerrar la sesión de administración como parte de la prueba.
6. No usar Docker para alojar NOVA ni modificar contenedores/redes Docker.
7. No tocar directorios de datos ni configuraciones de aplicaciones existentes.
8. No ejecutar comandos privilegiados ni iniciar la instalación hasta que el usuario apruebe explícitamente esa fase.
9. Si el gestor de paquetes propone retirar, actualizar o reemplazar paquetes ajenos a NOVA, cancelar y detener la prueba.
10. Si se observa cualquier degradación de un servicio preexistente, pérdida de conectividad o efecto no previsto, detener la línea de prueba y consultar al usuario.

## 3. Fase 0 — preparación fuera del servidor

- Implementar el esqueleto mínimo del paquete Debian y su unidad systemd.
- Construir `.deb` amd64 en CI o entorno aislado; no compilar sobre el servidor de producción.
- Revisar `control`, `Depends`, permisos, rutas, scripts `preinst/postinst/prerm/postrm`, unidad systemd y contenido completo.
- Ejecutar validaciones estáticas: `dpkg-deb --info`, `dpkg-deb --contents`, `lintian` y pruebas de scripts.
- Revisar explícitamente que los scripts de paquete no ejecuten comandos sobre Docker, red, firewall, Tailscale ni servicios distintos de NOVA.
- Evitar dependencias nuevas si el servidor no las tiene. No permitir que APT instale, actualice o retire dependencias del sistema sin revisión explícita de la simulación.
- Mantener el artefacto como pre-release de desarrollo, identificado por versión y SHA-256. No publicarlo como release estable.

**Puerta:** no avanzar al servidor hasta que el paquete y sus scripts hayan pasado la revisión y exista un procedimiento de reversión probado en lo posible fuera del host.

## 4. Fase 1 — inventario de solo lectura en el servidor

Con autorización para ejecutar únicamente diagnóstico de lectura, recoger y registrar:
- Identificación exacta del SO/base: `/etc/os-release`, codename Ubuntu base y arquitectura dpkg.
- Versiones de kernel, systemd, dpkg y APT.
- Estado general de `dpkg --audit` y `apt-get check`.
- Espacio libre e inodos de los sistemas de archivos que alojarán NOVA.
- Memoria disponible y carga del sistema.
- Existencia previa de `/opt/nova`, `/etc/nova`, `/var/lib/nova`, `/var/log/nova`, usuario/grupo NOVA y unidad systemd NOVA.
- Estado de servicios y contenedores existentes, sin reiniciarlos ni modificarlos.
- Disponibilidad del puerto elegido y rutas de red actuales.
- Estado de conectividad LAN/Tailscale y acceso administrativo actual.

La captura se debe sanitizar: no registrar credenciales, tokens, variables de entorno secretas, claves, IP públicas ni contenido privado de aplicaciones.

**Criterio PASS:** Mint 22.3, base/codename, amd64 y systemd confirmados; gestor de paquetes consistente; espacio suficiente; rutas, usuario, unidad y puerto de NOVA libres; servicios existentes estables. Cualquier discrepancia se registra y detiene la fase.

## 5. Fase 2 — evaluación de impacto y reversión

Antes de instalar:
- Guardar inventario de paquetes instalados y estado de servicios previo, sin copiar secretos.
- Guardar el SHA-256 y la versión exacta del `.deb`.
- Ejecutar simulación APT de la instalación local y revisar todas las acciones propuestas.
- Confirmar que no habrá eliminación ni actualización de paquetes existentes y que las dependencias necesarias ya están satisfechas, o presentar por separado cualquier dependencia adicional para aprobación.
- Verificar que las rutas de NOVA no existen o están vacías y que no se sobrescribirá contenido ajeno.
- Definir cómo retirar exclusivamente el paquete NOVA y verificar la preservación de configuración/datos según la semántica `remove`/ `purge`.
- Mantener una sesión administrativa alternativa o acceso físico disponible; no depender de NOVA para recuperar el host.

**Criterio PASS:** simulación sin cambios ajenos a NOVA, rutas libres, artefacto identificado, reversión revisada y conectividad administrativa confirmada.

## 6. Fase 3 — instalación controlada

Solo después de autorización explícita del usuario:
1. Instalar únicamente el archivo local revisado, usando APT para resolver metadatos Debian.
2. No aceptar automáticamente cambios adicionales propuestos por APT.
3. Verificar que el paquete registrado corresponde a la versión y SHA-256 revisados.
4. Inspeccionar usuario/grupo, permisos, directorios, unidad systemd y scripts ejecutados.
5. Confirmar que no se alteraron paquetes, servicios, contenedores, red ni firewall ajenos a NOVA.
6. No realizar reinicios del host.

La política de inicio de la unidad NOVA deberá definirse antes de construir el paquete de prueba. Para la primera validación, el servicio debe escuchar únicamente en loopback (127.0.0.1) y no exponerse a LAN/Tailscale ni Internet. El acceso remoto se validará en una fase posterior, después de revisar autenticación, autorización, binding y firewall sin modificarlos.

## 7. Fase 4 — verificación funcional y no interferencia

Comprobar:
- `dpkg -s nova-server-manager` refleja estado instalado y versión correcta.
- `systemctl status` de la unidad NOVA, habilitación/arranque según la política aprobada y logs propios.
- Health endpoint local responde correctamente.
- El proceso corre con usuario no privilegiado; no ejecuta el backend web como root.
- El runtime CPython es privado y NOVA no instala ni modifica Python/pip global del host.
- Directorios y permisos coinciden con el diseño.
- CPU, RAM y disco permanecen dentro de límites acordados.
- Los servicios preexistentes mantienen los mismos estados y comportamiento; Docker y sus contenedores no se han reiniciado ni recreado.
- LAN, Tailscale y sesión administrativa siguen operativas.
- No se han abierto puertos ni cambiado reglas de firewall.

**Criterio PASS:** todas las verificaciones anteriores cumplen y existe evidencia reproducible. La respuesta local valida el servicio básico, no certifica todavía acceso remoto, seguridad completa del panel ni compatibilidad general.

## 8. Fase 5 — desinstalación y comprobación de reversión

Tras registrar la prueba funcional, y con autorización explícita:
- Detener y retirar únicamente la unidad NOVA.
- Ejecutar `apt remove nova-server-manager` y comprobar que no quedan archivos ejecutables/unidad del paquete.
- Confirmar que la configuración y datos se preservan según política Debian.
- No ejecutar `purge` ni borrar `/etc/nova` o `/var/lib/nova` salvo autorización separada y explícita.
- Comprobar otra vez los servicios, contenedores, conectividad, firewall y paquetes preexistentes.
- Si se decide mantener NOVA instalada tras un PASS, documentar esa decisión en lugar de desinstalar.

## 9. Criterios de parada inmediata

Detener y no continuar con la fase dependiente si:
- APT propone retirar/actualizar paquetes ajenos a NOVA o resolver dependencias inesperadas.
- El paquete intenta alterar servicios, red, firewall, Docker o Tailscale.
- Hay colisión de rutas, usuario, unidad o puerto.
- Falla el arranque, health check o permisos de NOVA.
- Se detecta degradación de Jellyfin, GameAP, Docker, Tailscale, SSH o conectividad.
- Aparece consumo anómalo, falta de espacio, error de dpkg o estado inconsistente.
- No se puede verificar la reversión.

Para FAIL, INCONCLUSIVE o BLOCKED: registrar evidencia y alcance, detener la línea y preguntar al usuario si desea investigar/corregir o dejar el trabajo en pausa. No reintentar sin autorización.

## 10. Registro de resultados

Cada fase significativa tendrá registro separado con fecha, commit, versión/SHA-256 del paquete, SO/base, arquitectura, entorno físico, procedimiento, resultado PASS/FAIL/INCONCLUSIVE/BLOCKED, evidencia sanitizada, limitaciones y decisión del usuario.

Un PASS de instalación en este servidor solo valida Linux Mint 22.3 x86_64 en el alcance probado. No certifica Ubuntu Server 24.04, ARM64, instalación offline completa ni repositorio APT firmado.

## 11. Estado actual y siguiente paso

- Plan de prueba en caliente: **APROBADO COMO PLAN**.
- Inventario del servidor para esta prueba: pendiente.
- Construcción del paquete Debian: pendiente.
- Instalación o modificación del servidor: **NO AUTORIZADA / NO EJECUTADA**.
- Próximo paso técnico: revisar el código real y diseñar el primer paquete mínimo, construirlo fuera del servidor, validar el artefacto y después solicitar autorización para el inventario de solo lectura del host.
