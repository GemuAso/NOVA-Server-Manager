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

## Etapa 1 — base del instalador

**Criterio obligatorio aprobado (2026-12-04):** el usuario ejecuta el instalador sin instalar manualmente Python, pip ni dependencias. NOVA proporciona/descarga su runtime privado Python >=3.11 y las dependencias necesarias; nunca modifica el Python del sistema. La distribución online y offline debe converger en el mismo servicio instalado.
- [x] Definir runtime mínimo: Python 3.11 o superior (decisión aprobada 2026-12-04).
- [x] Comprobar creación y aislamiento de un entorno virtual Python en Mint 22.3 (2026-12-04): PASS con Python 3.12.3 y pip 24.0; prueba temporal, sin cambios en el sistema.
- [x] Crear manifiesto inicial de dependencias directas con versiones fijadas: FastAPI 0.165.1 y Uvicorn 0.55.0 (2026-12-04).
- [x] Registrar las 14 versiones resueltas en `requirements-lock.txt` tras instalación temporal en Mint 22.3 x86_64 / Python 3.12.3 (2026-12-04); `pip check` PASS.
- [x] Aprobar distribución autónoma: NOVA proporciona y administra su propio runtime Python >=3.11; no exige Python/pip preinstalados ni modifica Python del sistema (2026-12-04).
- [x] Aprobar GitHub Releases como canal único y paquete autónomo `.tar.gz` por plataforma/base y arquitectura; instalar desde descarga GitHub o archivo local, sin repositorios APT/PyPI (2026-12-04).
- [x] Crear especificación inicial de bootstrap y formato de paquete (`docs/BOOTSTRAP_AND_PACKAGE_FORMAT.md`, 2026-12-04): diseño en desarrollo; define cadena de confianza, manifiesto Ed25519, SHA-256, extracción segura y criterios de aceptación.
- [ ] Resolver autenticidad inicial del bootstrap, en especial verificación offline mediante huella/canal independiente.
- [ ] Definir esquema final del manifiesto, codificación de clave pública, rotación/revocación y versión mínima de bootstrap.
- [x] Incorporar scripts y workflow para la prueba de concepto OpenSSL 3.5.10 x86_64 (2026-12-04); sintaxis Bash PASS en copias temporales de los contenidos recuperados de main.
- [ ] Ejecutar la prueba de concepto OpenSSL 3.5.10 desde fuente oficial en CI x86_64; comprobar firma upstream, SHA-256, enlace estático de libcrypto/libssl, dependencias y pruebas Ed25519/SHA-256. Estado 2026-12-04: BLOCKED, el entorno aislado no pudo resolver github.com y no se observó ejecución de CI. No integrar el binario hasta superar esta prueba.
- [ ] Repetir el build y las pruebas de forma nativa en ARM64/aarch64; no inferir compatibilidad desde x86_64.
- [ ] Implementar prueba de concepto de firma Ed25519 y verificación SHA-256, incluyendo casos negativos.
- [ ] Definir manifiesto firmado, hashes y política de fijación de artefactos para releases. Diseño aprobado: Ed25519 + SHA-256; clave pública anclada en bootstrap confiable.
- [x] Aprobar OpenSSL incluido en el bootstrap como verificador temporal del instalador (2026-12-04): no se instala en el host ni será dependencia de ejecución de NOVA; build portable/estático, implementación y pruebas siguen pendientes.
- [x] Probar runtime privado CPython 3.12.16 + dependencias actuales en Mint 22.3 x86_64 (2026-12-04): PASS temporal; no equivale a paquete offline ni valida ARM64.
- [ ] Construir runtime privado y dependencias versionadas con verificación criptográfica para x86_64 y ARM64.
- [ ] Implementar modalidad online que descargue automáticamente artefactos oficiales verificados.
- [ ] Preparar modalidad offline con runtime y dependencias incluidos; verificar que online y offline produzcan la misma instalación.
- [x] Probar instalación de dependencias desde wheels locales sin consultar índices (`--no-index --find-links`, 2026-12-04): PASS en Mint 22.3 x86_64 con CPython privado 3.12.16; 14 wheels instalados en un segundo entorno virtual y `pip check` PASS. La descarga de artefactos se realizó con conexión disponible; no se probó aislamiento físico de red.
- [x] Incorporar SHA-256 al lock para los 14 wheels del objetivo CPython 3.12/cp312 Linux x86_64 (2026-12-04).
- [x] Validar descarga e instalación con `--require-hashes` (2026-12-04): PASS para 14 wheels en CPython 3.12/cp312 Linux x86_64; instalación desde wheelhouse local con `--no-index`, `pip check` e importaciones correctas.
- [x] Ejecutar prueba negativa de integridad (2026-12-04): PASS; pip rechazó una copia alterada de un wheel por discrepancia de SHA-256.
- [ ] Validar el lock y runtime en Python 3.11.
- [ ] Validar dependencias y runtime en ARM64/aarch64.
- [ ] Validar en Ubuntu Server 24.04 headless.
- [ ] Construir el paquete autónomo `.tar.gz` de GitHub Release para x86_64.
- [ ] Probar instalación del paquete desde archivo local en un host de prueba limpio y sin conexión.
- [ ] Implementar modalidad online que descargue el mismo paquete desde GitHub Releases y verifique su autenticidad.
- [ ] Verificar que online y offline produzcan la misma instalación.
- [ ] Usuario de servicio sin privilegios.
- [ ] Directorios de aplicación, configuración y datos.
- [ ] Unidad systemd endurecida.
- [ ] Instalación idempotente y desinstalación segura.

## Etapa 2 — aplicación
- [x] Crear primer modo de desarrollo nativo y aislado, separado del instalador (2026-12-12).
- [x] API FastAPI y dashboard HTML de monitorización read-only.
- [x] Collectors read-only de sistema, memoria, CPU, filesystem raíz, interfaces/rutas, systemd activos y Docker/containers.
- [x] Launcher de desarrollo con venv privado local, dependencias con hashes y bind loopback por defecto.
- [x] CI smoke test en Ubuntu 24.04 x86_64, incluido arranque Uvicorn y comprobación HTTP de health, system, network, services, docker, overview y dashboard (run `48999706374`, commit `1a326d6a79ebffccba0422ce2fd227af2326f6bd`): PASS. https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/48999706374.
- [ ] Ejecutar y validar dashboard y collectors en el AMD Linux Mint 22.3 (prueba manual autorizada, todavía no ejecutada).
- [ ] Confirmar permisos reales de lectura de Docker como usuario normal.
- [ ] Mejorar métricas de CPU y telemetría periódica.
- [ ] SQLite y migraciones.
- [ ] Alta segura del administrador inicial antes de cualquier acceso remoto.
- [ ] Autenticación/autorización y configuración segura de acceso LAN.
- [ ] Puerto configurable (8765 por defecto en producción; 8766 reservado para desarrollo).

## Módulos posteriores
- [ ] Administración Docker/Compose con operaciones seguras, respaldos, actualizaciones y rollback (prioridad principal).
- [ ] Batería y estado de alimentación en el panel general.
- [ ] Registro y administración systemd.
- [ ] Adaptadores NetworkManager / Netplan / systemd-networkd.
- [ ] Gestión Wi-Fi y Ethernet con rollback.
- [ ] Tailscale y firewall.
- [ ] Logs, respaldos, actualizaciones y rollback transversales.


## Etapa 3 — módulos administrativos

Diseño aprobado y documentado en `docs/ADMIN_MODULES_DESIGN.md` (2026-12-12). Desarrollo en rama aislada `feature/admin-modules-phase1`, basada en `feature/native-dev-mode-clean`. No fusionar sin autorización.

- [ ] Base común: modelos de recursos, persistencia SQLite/migraciones, auditoría y contratos de adaptadores.
- [x] Módulo systemd read-only: descubrir unidades activas/inactivas, consultar estado y logs; CI PASS runs #10/#11. Registro explícito persistente pendiente.
- [ ] Plano de seguridad antes de mutaciones: autenticación, autorización por operación, helper privilegiado separado con lista blanca, socket Unix y auditoría.
- [ ] Módulo systemd: start/stop/restart/enable/disable solo después de completar el plano de seguridad y pruebas con dobles.
- [x] Módulo Docker read-only: distinguir CLI/daemon/acceso; descubrir contenedores detenidos y activos; agrupar Compose por labels; CI PASS run #19 (2026-12-12). Registro explícito persistente pendiente.
- [ ] Corregir fiabilidad del inventario Docker: truncamiento explícito, detalle por ID y consulta completa.
- [ ] Implementar start/stop/restart/logs de contenedores registrados con mocks y pruebas aisladas.
- [ ] Implementar operaciones Compose con alcance visible y validado.
- [ ] Gestionar política de reinicio como operación separada y verificable.
- [ ] Completar autenticación, autorización por recurso/acción, helper allowlisted y auditoría antes de exponer mutaciones; no otorgar grupo docker.
- [ ] Backup consistente, actualización por digest, healthcheck y rollback demostrado antes de habilitar actualización/recreación.
- [ ] Módulo de red: descubrir backend, interfaces, perfiles, direcciones, rutas y DNS en modo read-only.
- [ ] Diseñar y probar rollback de red independiente de FastAPI/Tailscale antes de cualquier cambio real.
- [ ] Integrar autenticación, helper y configuración de instalación sin ejecutar pruebas mutantes en el AMD hasta autorización expresa.
- [ ] Pruebas automatizadas de cada adaptador con dobles; CI por cada entrega.
- [ ] Pruebas no destructivas en Linux Mint 22.3 AMD y, posteriormente, Ubuntu Server 24.04 headless.

**Validación previa de la base:** el usuario confirmó el 2026-12-12 que el dashboard de desarrollo carga y presenta información de estado en Linux Mint 22.3 x86_64, commit `46983dd881712eda6b5ed22bb33ed0ce861df460`. Este PASS se limita a dashboard/monitorización y no valida los módulos de esta etapa.


### Resultado CI del primer adaptador systemd — FAIL

- Commit: `3b9e671c2159fe2ec691785c41ef05aed30dba4d`.
- GitHub Actions run #9: FAIL en las pruebas unitarias del adaptador; compilación Python PASS; pasos HTTP posteriores omitidos.
- Evidencia: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49001199411.
- Causa raíz aún no inspeccionada. Línea systemd detenida hasta recibir decisión del usuario para continuar diagnóstico/corrección o pausar.


### Revalidación systemd read-only — PASS CI (2026-12-12)

- Se corrigió la aceptación de identificadores de unidad que comienzan por guion.
- Commit: `352e1be74e53cbc3ab3520354df3b688d5eeeb1b`.
- Push run #10 PASS: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49001587376.
- Pull request run #11 PASS: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49001610763.
- Diez pruebas unitarias, compilación Python, endpoints HTTP y launcher Bash: PASS en CI.
- El fallo inicial permanece documentado. El PASS no valida mutaciones ni ejecución en el AMD.
- Estado del adaptador systemd: implementado y probado en CI (solo lectura); validación AMD pendiente. Las operaciones administrativas siguen bloqueadas por falta de autenticación y helper privilegiado.


## Registro de avance — módulos administrativos (2026-12-12)

### Docker/Compose: adaptador de descubrimiento read-only — PASS CI

- Rama: `feature/admin-modules-phase1`.
- Commits del adaptador, pruebas y API/dashboard: `e3b447c566beef774544889a1cccf7a4e47b0bb8`, `b29d065243dee9c467d0084866bfe8ed9dde002f` y `bc53742bb174b5c6adcaa56222cab1fb2ccfb1f4`.
- GitHub Actions run #19: **PASS**. https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49001816481
- Job `smoke`: instalación de dependencias, sintaxis Python, pruebas de collectors read-only, arranque de API y comprobación HTTP, sintaxis del launcher: todos los pasos completados correctamente.
- Alcance: CI valida detección de CLI/daemon/acceso, inventario de contenedores activos y detenidos, extracción de etiquetas Compose, límites y endpoints en Ubuntu 24.04 x86_64. No valida permisos Docker en el AMD, operaciones mutantes, registro persistente, helper ni autenticación.
- No se modificó el daemon, socket, grupo Docker ni contenedores reales.
- Estado: adaptador Docker read-only implementado y probado en CI; validación manual no destructiva en AMD pendiente.

### Estado actualizado de la etapa 3

- [x] Adaptador systemd read-only: inventario, detalle y logs; validado en CI en los runs #10 y #11. La incidencia inicial del run #9 se conserva documentada.
- [x] Adaptador Docker read-only: daemon, contenedores activos/detenidos y agrupación Compose por labels; validado en CI run #19.
- [ ] Ejecutar consultas read-only de systemd y Docker en el AMD, en el modo de desarrollo ya autorizado, sin iniciar/detener/recrear servicios ni cambiar permisos. Confirmar primero que el servidor temporal sigue en la rama/commit apropiados y con bind loopback.
- [ ] Implementar adaptador de diagnóstico de red read-only: identificar backend (NetworkManager, Netplan y systemd-networkd), interfaces, perfiles, direcciones, rutas y DNS.
- [ ] Diseñar persistencia/registro y auditoría antes de permitir que un recurso descubierto pase a administrado.
- [ ] Completar autenticación/autorización y helper privilegiado independiente antes de añadir cualquier endpoint mutante.
- [ ] Diseñar y probar rollback de red independiente de FastAPI/Tailscale antes de cualquier cambio de configuración real.
- [ ] Validar posteriormente en Ubuntu Server 24.04 headless.

Las operaciones start/stop/restart/enable/disable de systemd, start/stop/recreate/update de Docker/Compose y cambios DHCP/IP/DNS siguen **no implementadas y no autorizadas para pruebas reales**. El PASS de CI de adaptadores read-only no las habilita.


### Diagnóstico de red read-only — corrección aplicada; revalidación pendiente (2026-12-12)

- [x] Añadir `nova/core/network.py`, endpoint `GET /api/network/diagnostics`, pruebas unitarias y panel de consulta.
- [x] Corregir el fixture Netplan: el mock ahora devuelve el archivo solo para el patrón `*.yaml` y ningún resultado para `*.yml`. No se modificó el collector de producción.
- [x] Ampliar los filtros del workflow a `tests/**` y añadir smoke HTTP para `/api/network/diagnostics`.
- [ ] Ejecutar/revisar CI hasta obtener PASS para suite, API y launcher.
- [ ] Ejecutar después una consulta manual read-only en AMD, con el servidor de desarrollo en loopback.
- CI inicial run #27: **FAIL** — https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49002942044. Causa: mock de prueba duplicaba el mismo archivo en los patrones YAML/YML; 1 de 17 tests falló. Dependencias y compilación PASS; HTTP y launcher omitidos.
- Corrección del test: commit `6c27be7acafe039933e5e2e91267642f3ecf75ef`.
- Workflow ampliado (filtro `push`): commit `43c6871775ba506555690ecb7c08d5e5c34d4803`.
- Se detectó que el filtro `pull_request` seguía limitado al test anterior; corregido en commit `3214e99bec902350c4d03b4c0d0f6e37a983c212`.
- No se detecta aún un nuevo run asociado al head actual; lanzamiento manual disponible en https://github.com/GemuAso/NOVA-Server-Manager/actions/workflows/native-dev-smoke.yml (seleccionar rama `feature/admin-modules-phase1`).
- Ninguna operación ni prueba se realizó en el AMD; no hubo cambios de red, perfiles, DNS, firewall o servicios.


## Actualización de estado — 2026-12-12 (posterior a CI run #44)

### Etapa 3 — módulos administrativos read-only
- [x] Adaptadores read-only de systemd, Docker/Compose y diagnóstico de red integrados en la rama `feature/admin-modules-phase1`.
- [x] Revalidación integrada manual del workflow sobre la rama funcional: run #44 **PASS** — https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49005619419.
- [x] En run #44: dependencias fijadas instaladas con `--require-hashes`; `compileall` PASS; 17/17 pruebas unitarias PASS; API FastAPI iniciada y smoke HTTP de health, system, network, services, docker, overview, systemd units, network diagnostics y dashboard PASS; sintaxis de `dev/run.sh` PASS.
- Entorno probado: runner GitHub-hosted Ubuntu x86_64, CPython 3.12.16. El workflow usó `actions/setup-python@v5`; esto no prueba el runtime privado que debe proporcionar el instalador.
- Alcance: validación CI de desarrollo read-only. No certifica Mint/AMD, permisos Docker reales, operaciones mutantes, helper privilegiado, rollback, instalador, instalación offline, ARM64 ni Ubuntu Server 24.04 headless.
- [ ] Validación manual no destructiva de inventarios read-only en AMD: pendiente; requiere procedimiento aprobado y no debe cambiar servicios ni permisos.
- [ ] Persistencia/registro explícito, auditoría y autenticación/autorización.
- [ ] Helper privilegiado separado y allowlist antes de cualquier operación mutante.
- [ ] Diseño y pruebas aisladas de rollback de red antes de cambios reales.

### Workflow CI en main — PR #5
- [x] PR #5 fusionado mediante Merge Commit tras autorización expresa: https://github.com/GemuAso/NOVA-Server-Manager/pull/5.
- Merge commit: `14f63088a3dc25729e1890a4788ca75adbe7b876`. El PR añadió el workflow a `main`; no añadió el código de la aplicación ni módulos administrativos.
- [x] Ejecutar manualmente `Native development mode smoke tests` seleccionando `feature/admin-modules-phase1`: run #44 PASS, enlace arriba.
- Los runs #39/#40 fallidos al ejecutarse en `main` se mantienen como historial; no se eliminan ni se reinterpretan como PASS. La rama `main` no contiene la aplicación administrativa, por lo que el workflow debe ejecutarse sobre la rama funcional.

### Historial de fallos conservado
- CI run #27 **FAIL** por fixture Netplan que duplicaba el mock para patrones YAML/YML: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49002942044. Se corrigió el test en commit `6c27be7acafe039933e5e2e91267642f3ecf75ef`; el collector de producción no se cambió por ese fallo.
- CI run #40 **FAIL** al ejecutar el workflow contra `main` sin `nova/` ni tests: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49004264238.
- CI run #44 es una ejecución independiente posterior y PASS sobre `feature/admin-modules-phase1`; no borra los fallos anteriores.

### Próximo orden de trabajo
1. Revisar y continuar los módulos read-only sin añadir mutaciones.
2. Preparar, si procede, un procedimiento manual no destructivo para validar consultas reales en AMD; no instalar NOVA productivamente ni usar sudo.
3. Diseñar persistencia/registro, autenticación/autorización, auditoría y helper privilegiado antes de cualquier operación de escritura.
4. Diseñar rollback de red independiente de FastAPI/Tailscale y probarlo en entorno aislado.
5. Mantener separada la línea del instalador: runtime privado, bootstrap/OpenSSL, firma y paquete GitHub Release online/offline siguen sin quedar validados por este workflow.
6. Completar pruebas Ubuntu Server 24.04 headless y ARM64 antes de declarar compatibilidad.


### Frontend funcional de módulos read-only — 2026-12-14

- [x] Crear rama aislada `feature/admin-modules-frontend-readonly` desde `feature/admin-modules-phase1`; PR #4 y `main` permanecen intactos.
- [x] Separar el dashboard HTML del módulo API y servirlo como archivo del paquete.
- [x] Añadir navegación y vistas funcionales para resumen, systemd, Docker/Compose y diagnóstico de red.
- [x] Añadir filtros de inventario, paginación de systemd, detalle de unidad y consulta de logs.
- [x] Añadir tarjetas de interfaces, rutas, DNS, backends y perfiles NetworkManager.
- [x] Conectar `offset` en `GET /api/systemd/units`, que antes no estaba expuesto por la ruta.
- [x] Añadir pruebas API/UI estáticas en `tests/test_dashboard_api.py`.
- [ ] Confirmar resultado final de CI push run #49300847499: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49300847499.
- [ ] Validar comportamiento visual y funcional en navegador (desktop/móvil) y corregir incidencias.
- [ ] Ejecutar validación manual read-only en AMD, únicamente cuando el usuario la solicite; sin sudo, sin instalación productiva, sin cambios de servicios/red/Docker y con bind loopback.
- [ ] Corregir la detección/reporting de stdout truncado en adaptadores Docker y network antes de declarar inventarios completos.
- [ ] Mantener las operaciones mutantes bloqueadas hasta implementar autenticación/autorización, helper allowlisted, auditoría y rollback independiente de red.

- [x] CI frontend PR #6: run **49301097472 PASS**; 26/26 pruebas unitarias, compilación Python, smoke HTTP, sintaxis JavaScript mediante Node y sintaxis Bash. https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49301097472.
- [ ] Prueba real en navegador (interacción, responsive y estados vacíos/errores); CI actual solo valida sintaxis JS y presencia/servicio HTML.


## Repriorización aprobada — 2026-12-14

El módulo requerido es **Administrar contenedores Docker/Compose**, no administrar repositorios Git. No crear una integración Git para esta necesidad. La UI actual es read-only y todavía no permite ejecutar las funciones centrales del producto.

Orden de trabajo:
1. Corregir la fiabilidad del inventario Docker y reportar cualquier truncamiento.
2. Preparar modelos/registro explícito y operaciones de ciclo de vida mediante contratos cerrados, mocks y un daemon de prueba desechable.
3. Completar Compose y política de reinicio con alcance visible, confirmación, auditoría y verificación posterior.
4. Implementar backup consistente, actualización controlada por digest, healthcheck y rollback probado antes de recrear o actualizar.
5. Incorporar batería, estado de carga y alimentación externa al resumen; mostrar «No disponible» cuando no exista telemetría.
6. Continuar red con rollback independiente y systemd bajo el mismo plano de seguridad.

PR #6 sigue Draft y sin merge. No modificar `main` ni PR #4. No detener, recrear, actualizar ni modificar contenedores reales del AMD; no cambiar permisos Docker, socket, grupo, firewall o servicios.


## Registro de implementación inicial — Docker y batería (2026-12-14)

- Docker: `nova/core/docker.py` diferencia truncamiento de stdout del límite de paginación y expone `collection_truncated` y `total_count`. La interfaz informa explícitamente si la captura quedó incompleta.
- Batería: `nova/core/collectors.py` consulta `/sys/class/power_supply/` sin privilegios y devuelve porcentaje/estado de batería y conexión de alimentación externa. El panel Resumen muestra esos campos y «No disponible» cuando no hay telemetría.
- Pruebas nuevas: `tests/test_docker_readonly.py` amplía cobertura de truncamiento; `tests/test_power_supply.py` cubre batería presente, host sin batería y capacidad inválida.
- No se ejecutaron pruebas localmente ni en el AMD. La validación CI quedó completada en run #49313343497: PASS, 31/31 pruebas y smoke HTTP. No equivale a prueba visual en AMD ni valida mutaciones.
- El desarrollo sigue read-only; no se ejecutaron comandos Docker en el AMD ni se cambiaron contenedores, permisos o servicios.


### Validación CI — 2026-12-14

- GitHub Actions run [#49313343497](https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49313343497): **PASS** para el commit `ad4873c6e6719ffddc0fa49a594a8981487c273b` en `feature/admin-modules-frontend-readonly`.
- Ubuntu 24.04.5, CPython 3.12.16; `compileall`, 31/31 pruebas unitarias, smoke HTTP de API/dashboard, sintaxis JavaScript y `bash -n dev/run.sh` aprobados.
- La ejecución valida la implementación read-only de truncamiento Docker y telemetría de batería. No prueba operaciones mutantes, Compose administrativo, backups/rollback, ni comportamiento en el AMD.
## Docker: registro explícito y contratos cerrados — 2026-12-14

- [x] Añadir nova/core/docker_admin.py con registro SQLite separado del daemon: alta idempotente, consulta, listado y baja del registro.
- [x] Validar IDs de contenedor, nombre, imagen y origen permitido; registrar solo selección explícita.
- [x] Definir planes inmutables con argumentos fijos para start, stop, restart, detalle, logs y política de reinicio (consulta/cambio).
- [x] Marcar operaciones mutantes como sujetas a confirmación; establecer límites de tiempo y logs (1–500 líneas).
- [x] Añadir pruebas unitarias simuladas para persistencia, idempotencia, validación, allowlist y contratos.
- [x] CI PASS run #49315859586 para commit `cd3e572e8db6f5a764e412ebf4c99d42b705f896`: 42/42 pruebas unitarias, compileall, smoke HTTP read-only, sintaxis JS y Bash. Runner Ubuntu 24.04 x86_64 / CPython 3.12.16.
- [ ] Integrar el registro con la UI (descubierto / registrado / no registrado) y permitir seleccionar contenedores existentes.
- [ ] Implementar autenticación/autorización, auditoría y helper Unix socket antes de ejecutar planes o exponer mutaciones.
- [ ] Añadir asistente para crear contenedores nuevos y flujo Compose guiado/importación, con revisión previa y protección de datos persistentes.
- [ ] Probar ejecución solo con mocks y daemon/contenedores desechables aislados; no usar contenedores reales del AMD.

**Límite de esta entrega:** los planes no se ejecutan, no existe ejecutor mutante ni endpoint HTTP de escritura. El desarrollo NOVA sigue read-only y no se modificó Docker en el AMD.

Run #49315859586: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49315859586. Este PASS no prueba ejecución Docker real ni operaciones mutantes.
## Plano de seguridad: primitivas iniciales — 2026-12-14

- [x] Crear AuthStore SQLite con usuarios/roles y PBKDF2-HMAC-SHA256 (600.000 iteraciones, salt aleatorio).
- [x] Crear sesiones opacas almacenando solo SHA-256 del token, con expiración y revocación.
- [x] Revocar sesiones al cambiar contraseña o desactivar usuario.
- [x] Definir matriz de permisos por rol con denegación por defecto.
- [x] Crear AuditLog estructurado y append-only a nivel de triggers SQLite, sin campos de detalles libres.
- [x] Añadir pruebas para credenciales, sesiones, revocación, roles, validación y protección de auditoría.
- [ ] Diseñar bootstrap seguro del primer administrador y ciclo de vida de usuarios sin contraseña predeterminada ni secretos en repositorio.
- [ ] Integrar login/logout en API con cookie HttpOnly, SameSite, Secure en despliegue TLS, protección CSRF y limitación de intentos.
- [ ] Añadir middleware/dependencias que construyan Principal exclusivamente desde sesión validada y registren eventos de autenticación/autorización.
- [ ] Separar permisos/identidades y archivos de base de datos entre API no privilegiada y helper.
- [ ] Implementar helper Unix socket con verificación de SO_PEERCRED, allowlist cerrada, validación duplicada, timeouts y auditoría; sin shell ni argumentos arbitrarios.
- [ ] No exponer endpoints mutantes ni ejecutar planes Docker hasta completar y probar la integración anterior.

**Validación CI:** run #49317381994 PASS (54/54) para la primera versión de las primitivas; revalidación endurecida run #49317627506 PASS (55/55) en commit `8484f345f7f5ef40d80ea7b6f14dfc636057eadc`, Ubuntu 24.04 x86_64 / CPython 3.12.16. Ambas son pruebas CI; no validan seguridad de despliegue ni integración HTTP.

### Bootstrap inicial del administrador — implementación en rama; CI pendiente (2026-12-14)

- [x] Añadir `AuthStore.create_first_admin` con transacción `BEGIN IMMEDIATE`, rol admin fijo y rechazo si ya existe cualquier usuario.
- [x] Añadir CLI interactiva `python -m nova.security_cli bootstrap-admin --db RUTA_NUEVA`; contraseña oculta, confirmación, sin valores predeterminados, archivo SQLite con permisos 0600 y rechazo de rutas existentes.
- [x] Añadir pruebas con SQLite temporal para primer admin, segunda ejecución, contraseña no coincidente, directorio ausente e identidad inválida.
- [ ] Obtener CI PASS de compileall, suite completa, smoke HTTP read-only, JavaScript y Bash.
- [ ] Diseñar e integrar después login/logout HTTP, cookies, CSRF, rate limiting y dependencias de sesión; no exponer mutaciones.
- [ ] Mantener API read-only hasta completar helper Unix socket y sus pruebas aisladas.

### Validación del bootstrap inicial — BLOCKED (2026-12-14)

- La implementación de bootstrap y sus cinco pruebas están en feature/admin-modules-frontend-readonly, HEAD f349a981a360e93873e82bcdbc91490fe55262ee.
- Se intentó descargar el snapshot del commit para validar en entorno aislado; la resolución DNS de codeload.github.com falló. La ejecución se detuvo antes de compileall y unittest: no hubo pruebas ejecutadas.
- No aparece run de GitHub Actions asociado al HEAD ni checks combinados. No declarar PASS.
- Workstream detenido según el estándar de documentación. Solicitar decisión antes de diagnóstico/reintento o de continuar con integración HTTP.

### Reintento de verificación del bootstrap — CI PASS (2026-12-14)

- El estado BLOCKED anterior correspondía al intento de descargar codeload y a una consulta incompleta; no representó fallo de tests.
- Run #49318969826 PASS para código `f349a981a360e93873e82bcdbc91490fe55262ee`; run #49319155092 PASS para HEAD documental `228c6c96c135c0393d01356f842a40424faf9036`.
- Run #49319155092: Ubuntu 24.04.5 / CPython 3.12.16; compileall, 60/60 pruebas (incluidas 5 bootstrap), smoke HTTP read-only, JavaScript y Bash PASS. https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49319155092
- Bootstrap inicial queda implementado y CI-validado. No implica que login HTTP, cookies, CSRF, rate limiting o mutaciones estén disponibles.

## Integración HTTP de autenticación — en desarrollo; detenida por FAIL (2026-12-14)

- [x] Añadir endpoints opcionales de status, CSRF, login, logout y sesión actual, activados por `NOVA_AUTH_DB`.
- [x] Cookies de sesión HttpOnly/SameSite=Strict/Secure por defecto; CSRF cookie/header y validación de Origin.
- [x] Proteger endpoints read-only con sesión cuando auth está configurada; sin mutaciones.
- [x] Añadir rate limiting SQLite por bucket hash y auditoría de login/logout.
- [x] Añadir pruebas ASGI para flujo HTTP y rate limit.
- [ ] Corregir la prueba fallida de rate limit y revalidar suite completa.
- [ ] Revisar cookies detrás de TLS/proxy confiable y manejo de configuración de despliegue.
- [ ] Añadir UI de login y ciclo de sesión solo después de validar la API.
- [ ] Mantener helper Unix socket y mutaciones bloqueados hasta completar esta etapa y sus pruebas.

**FAIL:** GitHub Actions run #49320837310; 63 pruebas, 1 fallo en `test_login_rate_limit_success_cleanup_and_persistence` (expectativa incorrecta: esperaba bloqueo tras 1 intento, el umbral es 5). `compileall` pasó; smoke HTTP y comprobaciones posteriores omitidas. https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49320837310. No continuar sin autorización del usuario.

### Segunda ejecución automática — FAIL (2026-12-14)

- Run #49320947400, commit `069ef062dde0d7d9e5bf73c0b391e4dad21de7a4`, push, Ubuntu 24.04.5 / CPython 3.12.16.
- 68 pruebas ejecutadas; mismo único fallo en `test_login_rate_limit_success_cleanup_and_persistence` (la prueba espera bloqueo tras un intento; política configurada de cinco). `compileall` PASS.
- Las cinco pruebas nuevas del flujo HTTP (`tests/test_api_auth.py`) pasan: auth status/protección de lectura, CSRF, validación de Origin, cookie HttpOnly, throttling a cinco fallos y logout/revocación. Smoke HTTP general, JS y Bash quedaron omitidos por el fallo de unittest.
- https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49320947400. Workstream detenido; no corregir ni reintentar sin autorización explícita.

### Revalidación tras corrección de rate limit — PASS (2026-12-14)

- [x] Corregir test_login_rate_limit_success_cleanup_and_persistence para que refleje cinco intentos fallidos antes del bloqueo.
- [x] Verificar bloqueo de 900 s tras el quinto fallo, persistencia en una nueva instancia AuthStore y limpieza del bucket.
- [x] Suite completa: 68/68 pruebas PASS.
- [x] compileall, smoke HTTP read-only, sintaxis JavaScript y Bash PASS.
- GitHub Actions run #49321443573 PASS, commit 5badc50692b8b12292422e34829ea1cdf72ccc2d, Ubuntu 24.04.5 / CPython 3.12.16: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49321443573.
- Los FAIL #49320837310 y #49320947400 quedan preservados en el historial; este PASS es una ejecución posterior independiente.
- [ ] Revisar política de cookies con TLS/proxy confiable, fail-closed para configuración de despliegue, límites de rate limit y pruebas adicionales de sesión.
- [ ] Revisar autorización por permiso/rol en dependencias HTTP, no solo autenticación.
- [ ] Implementar helper Unix socket con SO_PEERCRED, separación de identidad y almacenamiento de API/helper.
- [ ] Mantener todas las rutas mutantes deshabilitadas hasta helper, autorización y auditoría validados.

### Rate limiting agregado por cliente — PASS (2026-12-14)

- [x] Mantener cinco fallos/15 min por combinación usuario/cliente.
- [x] Añadir 20 fallos/15 min agregados por cliente con bucket hash separado.
- [x] Comprobar ambos límites en login; al fallar registrar ambos; en login exitoso limpiar ambos buckets aplicables.
- [x] Probar múltiples nombres de usuario desde un mismo cliente, persistencia SQLite, aislamiento de cliente y HTTP 429.
- CI run #49322218529 PASS: 70/70 pruebas, compileall, smoke HTTP read-only, JavaScript y Bash; Ubuntu 24.04.5 / CPython 3.12.16. https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49322218529.
- Limitación pendiente: request.client.host identifica el proxy como cliente si hay reverse proxy; no confiar en X-Forwarded-For hasta diseñar lista de proxies confiables y validarla.

### Permisos explícitos en rutas read-only — PASS (2026-12-14)

- [x] Sistema, red y systemd requieren `system.read`.
- [x] Docker requiere `docker.read`; overview exige ambos permisos.
- [x] La dependencia traduce AuthorizationError a HTTP 403 y conserva modo de desarrollo loopback read-only sin DB de auth.
- [x] Prueba API con rol viewer y verificación de llamadas a la matriz de permisos.
- CI run #49322604340 PASS: 71/71 pruebas, compileall, smoke HTTP, JavaScript y Bash. Ubuntu 24.04.5 / CPython 3.12.16. https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49322604340.
- [ ] Implementar helper Unix socket con SO_PEERCRED y autorización de operaciones host-side antes de cualquier ruta mutante.

### Protocolo de helper y SO_PEERCRED — PASS (2026-12-14)

- [x] Añadir parser JSON estricto, versión de protocolo, límite 4096 bytes, rechazo de claves duplicadas/campos extra y operaciones fuera de allowlist.
- [x] Validar ID Docker, parámetros de logs/restart policy y marca de confirmación para mutaciones.
- [x] Añadir lectura Linux SO_PEERCRED en AF_UNIX y verificación contra allowlist explícita de UID.
- [x] Probar socketpair Unix real, UID autorizado/no autorizado, payloads malformados, parámetros fuera de rango y operaciones no permitidas.
- CI run #49323205296 PASS: 81/81 pruebas, compileall, smoke HTTP read-only, JavaScript y Bash; Ubuntu 24.04.5 / CPython 3.12.16. https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49323205296.
- [ ] Diseñar amenaza y frontera de confianza API/helper: SO_PEERCRED identifica proceso API, no usuario web; el helper no debe confiar en actor declarado por API.
- [ ] Implementar listener Unix socket y servicio helper separado con dueño/grupo/modo restrictivos, UID API explícito, límites de mensajes, timeouts y apagado seguro.
- [ ] Implementar registro de recursos protegido por helper y revalidación de cada operación; ningún acceso general al socket Docker desde API.
- [ ] Añadir adaptador ejecutor con argumentos fijos, timeout/output cap y auditoría host-side; primero mocks y daemon desechable.
- [ ] No exponer endpoints mutantes ni operar Docker real hasta completar pruebas de helper y revisión de seguridad.

### Servidor helper Unix — primer intento FAIL (2026-12-14)

- Se añadió esqueleto de listener Unix no privilegiado con UID allowlist, validación de path/directorio, socket mode 0600/0660, lectura acotada y dispatcher opcional (ausente por defecto; responde operation_unavailable).
- CI run #49323861322 FAIL: compileall PASS; 82 tests contados, 81 pasaron y test_helper_server falló al importar: NameError `os` no definido en línea 2. Smoke HTTP, JS y Bash omitidos. Ubuntu 24.04.5 / CPython 3.12.16. https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49323861322.
- No se corrigió ni reintentó. Detener workstream helper hasta autorización del usuario.
- No se ejecutó helper en AMD, no se creó socket real allí y no hay dispatcher Docker.

### Revalidación del servidor helper — segundo FAIL (2026-12-14)

- Corregida la importación `os` en test_helper_server.py, commit `e600004c263250b26595235b050d6a0511e4e8b4`.
- Runs #49324793290 (push) y #49324813348 (PR) FAIL. Compileall PASS; 91 tests ejecutados, 90 PASS, una ERROR en `test_unauthorized_peer_is_closed_without_response`: cliente obtiene `ConnectionResetError` en `recv()` cuando el servidor cierra el socket de un UID no autorizado. Los pasos HTTP/JS/Bash se omitieron.
- Contrato pendiente: determinar si se acepta cierre abrupto sin respuesta o se implementa cierre ordenado/drenaje seguro. No corregir ni reintentar sin autorización explícita.
- No se desplegó helper ni se operó Docker/AMD.


### Resolución del test de cierre helper — CI PASS (2026-12-14)

- [x] Ajustar el cliente de prueba para aceptar EOF o `ConnectionResetError` al cerrar un peer no autorizado con datos entrantes pendientes, conservando cualquier byte leído para que la aserción detecte una respuesta indebida.
- [x] Mantener el servidor sin respuesta al UID no autorizado; no se cambió el código de `helper_server.py`.
- [x] CI push #49326292953 PASS y PR #49326307675 PASS: suite, compileall, smoke HTTP read-only, JavaScript y Bash; Ubuntu 24.04.5 / CPython 3.12.16.
- [ ] Diseñar y revisar el servicio helper de producción, la identidad API/helper, permisos, registro root-owned y auditoría antes de cualquier ejecución privilegiada.
- [ ] Mantener endpoints mutantes y ejecución Docker real deshabilitados hasta completar revisión de seguridad y pruebas aisladas.
- No se desplegó el helper ni se hicieron cambios en AMD, Docker real, red o servicios.


### Contrato de seguridad del helper privilegiado — diseño documentado (2026-12-14)

- [x] Crear docs/HELPER_SECURITY_DESIGN.md con la frontera de confianza Web principal/API/helper, identidad SO_PEERCRED y límites de confianza ante compromiso de API.
- [x] Definir identidades OS dedicadas: API sin acceso al socket Docker ni grupo docker; helper separado; socket bajo directorio root-owned no escribible por API; datos/registro/auditoría del helper separados y root-owned.
- [x] Definir primera allowlist limitada a inspect/logs/start/stop/restart/política de reinicio sobre contenedores registrados explícitamente.
- [x] Excluir de la primera fase create/run, Compose up/down/recreate, exec, remove/prune, pull/update, volúmenes/redes, mounts y cambios de host. Crear/Compose requieren especificación y revisión de seguridad independientes.
- [x] Definir registro protegido por helper, revalidación contra Docker, ejecutor con argv fijo, salida acotada por streaming, timeout, postcondición, auditoría e idempotencia por request ID.
- [ ] Implementar helper de producción y servicio systemd conforme al contrato, sin activar endpoints mutantes.
- [ ] Implementar registro root-owned independiente del registro UI y pruebas de revalidación/recursos reemplazados.
- [ ] Implementar ejecutor fijo con mocks y pruebas de timeout/output cap; no usar Docker del AMD.
- [ ] Implementar cliente API y autorización por permiso solo después de validar helper y auditoría.
- [ ] Ejecutar pruebas Docker únicamente contra daemon/contenedores desechables aislados y documentar cualquier FAIL antes de continuar.

**Estado:** diseño documentado; no es implementación ni autorización de despliegue. PR #6 sigue Draft. No se creó servicio, socket en AMD, acceso Docker ni ruta mutante.


### Registro protegido del helper — CI PASS (2026-12-14)

- [x] Añadir nova/core/helper_registry.py separado de DockerRegistry de la aplicación.
- [x] Exigir ID completo de 64 caracteres y obtener metadata mediante inspector inyectado del lado helper; no aceptar nombre/imagen suministrados por el navegador.
- [x] Proteger directorio y SQLite: ruta absoluta, rechazo de symlink, propietario UID esperado, directorio privado y DB regular modo 0600.
- [x] Revalidar ID completo y timestamp de creación en cada operación; denegar recursos no registrados o cuya identidad haya cambiado.
- [x] Dar de baja solo el registro NOVA, sin operación Docker.
- [x] Añadir tests de permisos, propietario, symlink, ID, registro idempotente, inspección, revalidación y conflictos.
- CI push #49330274502 PASS y PR #49330285327 PASS: compileall, suite unitaria, smoke HTTP read-only, sintaxis JavaScript y Bash en Ubuntu 24.04 / CPython 3.12.16.
- Alcance limitado: pruebas con SQLite temporal y UID del runner; no prueba un proceso root, servicio systemd, Docker daemon, executor ni mutaciones.
- [ ] Conectar HelperRegistry al dispatcher solo después de implementar inspección real del daemon en helper y auditoría/idempotencia.
- No se ejecutó Docker real ni se modificó AMD. PR #6 sigue Draft y sin merge.


### Libro de solicitudes y auditoría del helper — CI FAIL (2026-12-14)

- Se añadieron a HelperRegistry tablas para solicitudes e historial de auditoría helper-side.
- El registro persiste el fingerprint antes de ejecución; request ID repetido con contenido diferente se rechaza; duplicados pendientes no deben ejecutarse de nuevo; solicitudes completadas conservan outcome/reason code.
- Auditoría estructurada registra peer UID/PID, request ID, operación, ID completo del contenedor, fase y outcome. Triggers SQLite bloquean UPDATE/DELETE ordinarios; no proporcionan evidencia criptográfica contra el dueño del archivo.
- Commit probado: a6f5a43bf5c3387403d0b6a21cc2b63e4bf179ea.
- Push #49330966527 FAIL y PR #49330983616 FAIL: compileall PASS; paso de suite unitaria FAIL; smoke HTTP, JavaScript y Bash omitidos. No se ha inspeccionado el log para localizar el test/causa exactos.
- Workstream pausado: no diagnosticar, corregir, reintentar ni avanzar al executor/API hasta autorización del usuario.
- La validación anterior del registro base (#49330274502/#49330285327/#49330572747 PASS) se conserva como resultado independiente.
- No se desplegó helper ni se ejecutó Docker/AMD.
