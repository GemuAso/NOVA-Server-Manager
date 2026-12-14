# Diseño de módulos administrativos

Estado: diseño aprobado para desarrollo por etapas. Este documento no declara implementadas las capacidades descritas.

## Alcance y orden

Prioridad funcional aprobada el 2026-12-14:
1. **Docker / Compose:** administración segura de contenedores y proyectos registrados; primero ciclo de vida acotado y después backups, actualizaciones y rollback demostrable.
2. **Panel general:** batería, estado de carga y alimentación externa cuando el host exponga esos datos; «No disponible» en equipos sin batería.
3. **Red:** diagnóstico read-only y diseño de rollback independiente antes de mutaciones.
4. **systemd:** registro y administración tras el plano común de seguridad.

Esta prioridad no elimina autenticación, autorización, auditoría ni helper como prerrequisitos para exponer mutaciones.

## Invariantes

- Descubrir no equivale a registrar; registrar no equivale a autorizar una operación.
- No tomar control de servicios, contenedores, proyectos Compose o perfiles de red automáticamente.
- No ejecutar comandos construidos desde entrada libre del usuario. Usar ejecutables y argumentos fijos, validación estricta, límites de tiempo y salida.
- La API web se ejecuta sin privilegios. Nunca ejecutar Uvicorn/FastAPI como root.
- No crear una interfaz genérica para ejecutar comandos, scripts o shell.
- Cada mutación debe tener autorización, confirmación explícita, resultado verificable y evento de auditoría.
- Las capacidades opcionales ausentes o inaccesibles se reportan como tales; no se instalan ni habilitan automáticamente.
- NOVA no debe ser dependencia de los servicios que administra.

## Plano de autorización y privilegios

Antes de habilitar mutaciones:
1. Implementar autenticación de administrador y autorización por operación/rol.
2. Crear un helper privilegiado separado, con interfaz local estrecha (socket Unix), identidad de peer verificada y lista cerrada de operaciones/argumentos.
3. El helper no acepta comandos, rutas ni argumentos arbitrarios; valida de nuevo cada solicitud y aplica timeout.
4. El usuario web no recibe acceso general a sudo ni al grupo Docker. No modificar membresías ni permisos existentes.
5. Registrar actor, recurso, operación, hora, solicitud resumida y resultado, sin secretos.
6. Rechazar por defecto acciones no soportadas o recursos no registrados.

El modo de desarrollo actual no tiene autenticación ni helper. Por tanto, permanece en loopback y no expondrá endpoints mutantes. La implementación y las pruebas unitarias con dobles pueden avanzar, pero ninguna acción privilegiada se probará en el AMD hasta que exista instalador/helper y el usuario autorice expresamente esa prueba.

## Módulo 1 — systemd

### Descubrimiento y registro
- Enumerar unidades de tipo service incluyendo activas, inactivas, fallidas y deshabilitadas; paginar/limitar resultados.
- Consultar por unidad estado de carga, estado activo, subestado, estado del archivo de unidad, descripción y ruta del fragmento.
- Mostrar unidades del sistema separadas de unidades de usuario.
- Registrar solo unidades .service seleccionadas por el administrador; conservar identificador externo y metadatos mínimos.
- No administrar systemd, dbus, ssh/sshd, red, almacenamiento, apagado/reinicio, Docker ni la propia unidad NOVA mediante una lista de protección inicial revisable.
- Operaciones previstas: start, stop, restart, enable, disable y logs recientes. Cada acción requiere recurso registrado, permiso, confirmación y auditoría. enable/disable no inicia/detiene por sí solo.

### Criterios de aceptación
- Descubrimiento devuelve unidades activas e inactivas sin cambiar estado.
- Registro es explícito, persistente e idempotente.
- Validación rechaza nombres inválidos, rutas, argumentos adicionales y unidades protegidas.
- Pruebas unitarias verifican que solo se envían argumentos fijos al adaptador.
- No se habilitan acciones HTTP de mutación hasta que autenticación y helper estén implementados.

## Módulo 2 — Docker y Compose

### Descubrimiento y registro
- Docker es opcional. Detectar CLI, daemon y permisos del usuario por separado.
- Descubrir contenedores existentes, incluyendo detenidos, con ID, nombre, imagen, estado, puertos, labels y política de reinicio.
- Descubrir proyectos Compose cuando sus metadatos permitan identificar el proyecto y su directorio; no inferir ni reconstruir archivos Compose ausentes.
- Registrar contenedor o proyecto de forma explícita. No asumir propiedad de todos los recursos del daemon.
- No agregar el usuario NOVA al grupo docker, no cambiar permisos del socket y no instalar Docker.
- Primera entrega funcional prevista: start, stop, restart, detalle y logs de contenedores registrados; mostrar y modificar política de reinicio como acción separada. Cada acción requiere alcance visible, confirmación, timeout, verificación posterior y auditoría.
- Compose debe mostrar proyecto, ruta/archivos identificados y servicios afectados. Bloquear operaciones ambiguas o cuyo alcance no pueda demostrarse.
- No ejecutar `down`, eliminar, recrear ni actualizar imágenes hasta implementar backup consistente y restaurable, aprobación reforzada, conservación del digest/definición anterior, healthcheck y rollback probado.
- Nunca borrar volúmenes, imágenes previas ni backups automáticamente. No otorgar grupo Docker ni cambiar permisos del socket.

### Criterios de aceptación
- Descubrimiento distingue daemon ausente, detenido, sin permisos y disponible.
- Listado incluye contenedores detenidos sin ejecutar cambios.
- Registro explícito e idempotente.
- Los argumentos se generan desde IDs validados, nunca desde shell o texto libre.
- Las pruebas de mutación usan mocks y un daemon/contenedores desechables aislados; nunca Jellyfin ni contenedores reales del AMD.
- La salida truncada debe identificarse explícitamente; no presentar inventarios parciales como completos.
- Ninguna mutación se expone en desarrollo sin autenticación y helper.

## Módulo 3 — Red

### Descubrimiento y diagnóstico
- Identificar interfaces, tipo/enlace, direcciones, rutas, DNS, perfiles y backend disponible.
- Detectar NetworkManager, Netplan y systemd-networkd sin asumir que todos están presentes.
- La primera implementación es de solo lectura; no ejecutar nmcli connection modify, netplan apply, reinicios de red ni cambios de firewall.

### Cambios transaccionales futuros
- DHCP/IP estática, prefijo, gateway, DNS y selección de perfil.
- Antes de aplicar: validar parámetros, detectar conflictos/solapamientos, guardar configuración recuperable y preparar rollback temporizado independiente de FastAPI y Tailscale.
- Aplicar cambio temporal, comprobar interfaz, dirección, ruta/gateway, DNS, conectividad y acceso de administración.
- Exigir confirmación explícita dentro del plazo; de lo contrario, rollback automático.
- Si no puede garantizarse recuperación independiente, rechazar la operación.
- No cambiar firewall, Tailscale, router ni interfaces fuera del alcance confirmado.

### Criterios de aceptación
- Diagnóstico read-only no modifica perfiles ni enlaces.
- Backend detectado explícitamente y capacidades reportadas.
- Simulaciones de rollback y fallos cubren pérdida de gateway, DNS, ruta y proceso web.
- Pruebas en AMD empiezan solo con consultas; cambios reales requieren autorización separada y plan de recuperación aprobado.

## Secuencia de entrega

A. Fiabilidad del inventario Docker y modelos/registro explícito de recursos.
B. Contratos de operaciones Docker (start/stop/restart/logs/detalle/política de reinicio), con pruebas de dobles; sin endpoints mutantes.
C. Plano común de seguridad: autenticación, autorización, auditoría y helper Unix socket con allowlist; solo entonces conectar acciones mutantes a una API autenticada.
D. Compose con alcance visible, validación y operaciones acotadas.
E. Backup consistente, actualización por digest, healthcheck y rollback demostrado.
F. Batería/potencia en el resumen; después red transaccional y systemd.
G. Integración del instalador y pruebas de aceptación en Mint y Ubuntu Server.

Cada entrega actualiza PROJECT_CONTEXT.md y ROADMAP.md. Las pruebas fallidas o inconclusas se registran y detienen la línea afectada según DOCUMENTATION_STANDARDS.md.


### Implementación del diagnóstico read-only — estado pendiente de CI (2026-12-12)

Se añadieron `nova/core/network.py`, `tests/test_network_readonly.py` y el endpoint `GET /api/network/diagnostics`. El dashboard de desarrollo muestra el resultado del diagnóstico.

Alcance implementado en código:
- Interfaces y direcciones IPv4/IPv6 a partir de `ip -j`.
- Tabla de rutas a partir de `ip -j route show table all`.
- Estado de NetworkManager y systemd-networkd consultado mediante `systemctl is-active`.
- Perfiles NetworkManager limitados a nombre, UUID, tipo y dispositivo; no se consultan ni muestran secretos.
- Detección de Netplan y nombres de archivos YAML, sin leer su contenido.
- DNS mediante `resolvectl dns`, con fallback de lectura a `/etc/resolv.conf`.
- Ejecución sin shell, argumentos fijos, timeout y límite de salida.

**Validación CI inicial:** run #27 FAIL por un fixture incorrecto: el mock devolvía el mismo archivo para los patrones disjuntos `*.yaml` y `*.yml`. La implementación de producción no se modificó por ese fallo.

**Corrección aplicada:** commit `6c27be7acafe039933e5e2e91267642f3ecf75ef` ajusta el mock para diferenciar ambos patrones. Commit `43c6871775ba506555690ecb7c08d5e5c34d4803` amplía el filtro `push` a `tests/**` y agrega smoke HTTP del endpoint. Se detectó que `pull_request` conservaba el filtro antiguo; corregido en commit `3214e99bec902350c4d03b4c0d0f6e37a983c212`. No aparece aún un run asociado al head actual; la revalidación debe lanzarse manualmente en la rama de esta fase.

No se ejecutaron comandos ni pruebas en el AMD; no se cambió configuración de red, perfiles, DNS, firewall ni servicios.


### Revalidación integrada CI — 2026-12-12

La rama administrativa superó el workflow integrado en GitHub Actions:
- Run #44 **PASS**: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49005619419.
- Rama/commit: `feature/admin-modules-phase1` / `6895d1a43d441f02e8e9c7498b17854b2712058b`.
- Entorno: runner Ubuntu 24.04 x86_64; CPython 3.12.16 de `actions/setup-python@v5`.
- Resultado: 17/17 pruebas unitarias PASS, compilación Python PASS, API FastAPI y smoke HTTP de los endpoints read-only (incluido `/api/network/diagnostics`) PASS, sintaxis del launcher PASS.
- Los fallos anteriores se conservan en PROJECT_CONTEXT.md y ROADMAP.md; esta ejecución es una revalidación independiente.
- Alcance: CI automatizada únicamente. No demuestra funcionamiento con daemon Docker/permisos reales del AMD, no valida Ubuntu Server headless ni ARM64, y no autoriza ni prueba mutaciones, helper privilegiado o rollback.
- La validación manual no destructiva de consultas en AMD sigue pendiente y debe mantenerse en loopback como usuario normal, sin sudo ni cambios de host.


### Repriorización — 2026-12-14

La necesidad principal aclarada por el usuario es administrar contenedores Docker, no repositorios Git. La interfaz read-only actual es solo observabilidad y no satisface aún el objetivo. La siguiente implementación debe corregir la fiabilidad del inventario (incluido truncamiento), preparar registro explícito y contratos de operaciones, probar ciclo de vida con dobles/daemon desechable y luego completar Compose. Backups, actualizaciones y rollback requieren recuperación demostrable. No se autorizan mutaciones en el AMD.


### Primera corrección de fiabilidad del inventario Docker — CI PASS (2026-12-14)

- `nova/core/docker.py` ahora devuelve una marca de truncamiento de salida del subproceso; `list_containers` distingue el límite de captura del límite de paginación y expone `collection_truncated` y `total_count`.
- El dashboard advierte cuando el inventario está incompleto por el límite de captura, en vez de presentarlo como una lista completa.
- Se añadieron pruebas para truncamiento de stdout y respuesta de inventario.
- La salida del subproceso sigue capturándose antes de recortarse; la marca evita afirmar integridad, pero no implementa paginación del lado del daemon ni un flujo de inventario incremental.
- No se añadieron operaciones mutantes. No se consultó ni modificó Docker en el AMD.
- Estado: código y pruebas publicados en la rama de trabajo; CI PASS en run #49313343497 para el commit `ad4873c6e6719ffddc0fa49a594a8981487c273b`.


### Validación CI — 2026-12-14

- GitHub Actions run [#49313343497](https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49313343497): **PASS** para el commit `ad4873c6e6719ffddc0fa49a594a8981487c273b` en `feature/admin-modules-frontend-readonly`.
- Ubuntu 24.04.5, CPython 3.12.16; `compileall`, 31/31 pruebas unitarias, smoke HTTP de API/dashboard, sintaxis JavaScript y `bash -n dev/run.sh` aprobados.
- La ejecución valida la implementación read-only de truncamiento Docker y telemetría de batería. No prueba operaciones mutantes, Compose administrativo, backups/rollback, ni comportamiento en el AMD.
### Registro persistente y contratos Docker — primera implementación (2026-12-14)

El registro NOVA se almacena separadamente del daemon Docker mediante SQLite. Solo una selección explícita del administrador crea/actualiza un registro; descubrir un contenedor no lo incorpora automáticamente. El identificador Docker validado es la identidad del recurso. El registro conserva nombre, imagen, origen (Docker/Compose) y fecha de incorporación. Quitar el registro elimina únicamente la referencia de NOVA: nunca detiene ni elimina el contenedor.

Se incorporó nova/core/docker_admin.py con:
- DockerRegistry: persistencia SQLite, alta idempotente, consulta/listado y baja del registro sin mutar Docker.
- Validación estricta de IDs hexadecimales, nombre, referencia de imagen y origen permitido.
- DockerActionPlan inmutable y build_action_plan: contratos de argumentos fijos para start, stop, restart, detalle, logs, consulta de política y cambio de política de reinicio.
- Límites de tiempo por acción, logs limitados a 1–500 líneas y allowlist de políticas no, always, unless-stopped y on-failure[:N].
- Acciones mutantes quedan marcadas con confirmación requerida; el módulo no contiene método de ejecución ni adaptador subprocess mutante y no está conectado a rutas HTTP.

Este alcance prepara contratos, no habilita administración operativa: faltan autenticación/autorización, auditoría, helper Unix socket y ejecutor allowlisted. La API de desarrollo permanece read-only.

### Incorporación y creación de contenedores nuevos

La experiencia final debe ofrecer tres caminos distintos:
1. **Registrar existente:** seleccionar un contenedor descubierto y añadirlo al registro NOVA sin recrearlo ni alterar su estado.
2. **Crear contenedor:** asistente visual para imagen/tag o digest, nombre, puertos, variables/secretos, volúmenes, red, política de reinicio y límites de recursos. Mostrar revisión previa, conflictos y consecuencias antes de desplegar.
3. **Desplegar Compose:** crear un proyecto desde un asistente o importar compose.yaml; identificar directorio, archivos y servicios afectados, y validar el alcance completo antes de aplicar.

Crear/desplegar requiere el plano común de seguridad, validación de configuración, confirmación, auditoría, comprobación de salud y estrategia de reversión. Las rutas/volúmenes persistentes deben quedar claramente identificadas; nunca eliminar datos persistentes automáticamente. Esta interfaz de creación no forma parte de los contratos de ciclo de vida de esta entrega y queda como siguiente fase tras el registro y helper seguro.

### Validación de registro y contratos Docker — CI PASS (2026-12-14)

- GitHub Actions run #49315859586: PASS, commit probado `cd3e572e8db6f5a764e412ebf4c99d42b705f896`, Ubuntu 24.04 x86_64, CPython 3.12.16.
- 42/42 pruebas unitarias PASS, incluidas 11 pruebas nuevas de registro SQLite y contratos; compilación Python, smoke HTTP read-only, sintaxis JavaScript y launcher Bash PASS.
- Las pruebas nuevas usan SQLite temporal y no ejecutan Docker ni comandos mutantes. No validan helper, autenticación, autorización, auditoría, ejecución real, Compose, AMD ni rollback.
### Primitivas iniciales del plano de seguridad — 2026-12-14

Se añadió `nova/core/security.py`, aislado de la API de desarrollo:
- `AuthStore`: usuarios SQLite con roles `admin`, `operator` y `viewer`; contraseñas derivadas con PBKDF2-HMAC-SHA256 (600.000 iteraciones y salt aleatorio de 16 bytes). No almacena contraseñas en claro.
- Sesiones opacas aleatorias; solo se persiste SHA-256 del token. Expiración entre 60 y 86.400 segundos, revocación individual, revocación global al desactivar usuario y al cambiar contraseña.
- `require_permission`: matriz explícita por permiso con denegación por defecto. Lectura para los tres roles; ciclo de vida/política Docker para operador/admin; creación, Compose, gestión de usuarios, systemd, red y auditoría para admin.
- `AuditLog`: eventos estructurados con actor, acción, recurso, resultado y códigos acotados; triggers SQLite impiden UPDATE/DELETE ordinarios. No acepta blobs libres de detalles.
- Validación de nombres, contraseñas, token de sesión, campos de auditoría y duración de sesión.

**No es todavía un sistema de autenticación desplegado.** No se añadieron rutas login/logout, cookies, middleware, formularios, creación inicial de administrador ni gestión de usuarios en la UI. No hay limitación de intentos/rate limiting, protección CSRF, política de cabeceras de cookies ni integración con proxy. La API sigue siendo read-only y no consume estas primitivas.

Los triggers de auditoría son una protección de aplicación contra cambios ordinarios, no un registro criptográficamente inmutable frente a quien controle el archivo SQLite. El proceso API y el helper deberán usar límites de permisos y separación de archivos/identidades; el helper deberá verificar el peer del socket y volver a autorizar cada solicitud. Ninguna operación Docker se ejecuta todavía.

## Bootstrap de la primera cuenta administrativa

La primera cuenta se crea fuera de HTTP mediante CLI interactiva. No hay contraseña predeterminada, endpoint público de alta ni secreto embebido en el paquete. El comando exige una ruta de base de datos nueva y solicita la contraseña con entrada no visible. La creación debe ser atómica: una transacción SQLite `BEGIN IMMEDIATE` verifica que no exista ninguna cuenta y crea un único usuario con rol `admin`. Las ejecuciones posteriores se rechazan.

El archivo de base de datos recién creado debe quedar accesible solo a la identidad de servicio/operador que lo administra (modo inicial 0600). El bootstrap no debe ejecutarse como root si el proceso de NOVA no será root; la propiedad y ruta definitiva de la base de datos se fijarán en el diseño del instalador y del servicio.

Esta etapa no constituye autenticación HTTP. Antes de integrar sesiones en FastAPI deben quedar diseñados cookies HttpOnly/SameSite, Secure bajo TLS, protección CSRF, rate limiting persistente, expiración/revocación, manejo de proxy confiable y separación de permisos entre API y helper. No exponer endpoints mutantes.

## Estado de integración HTTP de autenticación — 2026-12-14

La rama de desarrollo ya contiene endpoints opcionales GET /api/auth/status, GET /api/auth/csrf, POST /api/auth/login, POST /api/auth/logout y GET /api/auth/me. Cuando NOVA_AUTH_DB está configurada, las rutas de observabilidad requieren una sesión válida. El login usa cookie HttpOnly/SameSite=Strict/Secure por defecto, token CSRF doble cookie/header, validación de Origin y rate limit persistente (cinco fallos por usuario/cliente en 15 minutos). Se registran eventos de login/logout en AuditLog.

Validación CI: run #49321443573 PASS, 68/68 pruebas, compileall, smoke HTTP read-only, JavaScript y Bash en Ubuntu 24.04.5 / CPython 3.12.16. Runs fallidos anteriores se conservan como historial.

No declarar listo para despliegue: la opción de desactivar Secure para desarrollo existe; TLS/proxy inverso confiable y fail-closed de configuración deben revisarse antes de producción. Falta verificar autorización por permiso en cada operación, separar base de datos/identidades API y helper e implementar helper Unix socket con SO_PEERCRED. La API continúa sin endpoints mutantes.

### Rate limiting HTTP — ampliación validada (2026-12-14)

Además del límite individual de cinco fallos por usuario/cliente en 15 minutos, el login aplica un límite agregado de veinte fallos por cliente en la misma ventana. Los buckets se guardan como hashes en SQLite; el endpoint verifica ambos antes de autenticar. Pruebas CI run #49322218529 PASS (70/70, smoke HTTP y validaciones estáticas). El cliente se deriva de `request.client.host`; no se procesan cabeceras forwarded. Detrás de proxy, todos los usuarios pueden compartir el bucket hasta diseñar una configuración explícita de proxy confiable.

### Permisos HTTP de lectura — ampliación validada (2026-12-14)

Las rutas read-only ya usan la matriz require_permission: sistema/red/systemd exigen system.read, Docker docker.read, y overview exige ambos. La dependencia convierte denegaciones en HTTP 403. Un usuario viewer pasa la prueba de acceso a lectura. CI run #49322604340 PASS, 71/71 pruebas y smoke HTTP en Ubuntu 24.04.5 / CPython 3.12.16. No hay rutas mutantes; permisos de escritura deberán ser revalidados en el helper independiente.

## Protocolo de helper — primera capa validada (2026-12-14)

`nova/core/helper_protocol.py` implementa solo primitivas sin privilegios: parser JSON estricto (máximo 4096 bytes, campos exactos, claves duplicadas rechazadas), operaciones Docker cerradas, validación de ID/parámetros, confirmación requerida en solicitudes mutantes y lectura/verificación de credenciales Linux SO_PEERCRED para AF_UNIX contra una allowlist de UID.

CI run #49323205296 PASS: 81/81 pruebas, incluido socketpair Unix real, credenciales peer, allowlist, parser y parámetros; Ubuntu 24.04.5 / CPython 3.12.16. No se creó un listener, socket de servicio ni proceso privilegiado; no se ejecutaron comandos Docker.

**Frontera de confianza:** SO_PEERCRED identifica el proceso API local, no la identidad del usuario web. La API debe validar sesión/rol/permiso/confirmación; el helper debe volver a validar operación y recurso, y registrar la identidad OS del peer. No aceptar actor/rol declarados como identidad verificada. La bandera `confirmed` en el protocolo no demuestra por sí sola una interacción humana.

### Servidor helper Unix — primer intento de CI FAIL (2026-12-14)

Se añadió un esqueleto de servidor local no privilegiado. El primer run #49323861322 falló al importar `tests/test_helper_server.py` por `NameError: name 'os' is not defined` en línea 2; compileall pasó, 81 pruebas restantes pasaron y los pasos posteriores quedaron omitidos. No se corrigió ni reintentó. El helper no tiene dispatcher Docker y no se ejecutó como servicio. Mantener la etapa detenida hasta decisión del usuario.

### Revalidación del servidor helper — segundo intento FAIL (2026-12-14)

Tras corregir el import de `os`, CI alcanzó 91 pruebas: 90 pasaron y falló `test_unauthorized_peer_is_closed_without_response` con `ConnectionResetError` en el cliente al recibir el cierre del socket no autorizado. Runs #49324793290 y #49324813348. Compileall pasó; smoke HTTP, JavaScript y Bash se omitieron. Debe decidirse el contrato de cierre no autorizado (RST sin datos frente a EOF limpio/drenaje seguro). Etapa detenida hasta autorización.


### Resolución de la revalidación helper — CI PASS (2026-12-14)

La falla no requería modificar el servidor: el cierre de un socket Unix con datos entrantes sin leer puede producir `ConnectionResetError` en el cliente. Se actualizó solo el helper de prueba `exchange_once` para aceptar ese reset como cierre, sin descartar bytes ya recibidos. La prueba de peer no autorizado continúa exigiendo una respuesta de longitud cero; si recibe cualquier dato, falla. `nova/core/helper_server.py` permanece sin cambios.

CI push #49326292953 PASS y PR #49326307675 PASS: pruebas, compileall, smoke HTTP read-only, sintaxis JavaScript y Bash en Ubuntu 24.04.5 / CPython 3.12.16. Se levanta la pausa de validación del esqueleto, no la prohibición de desplegarlo como servicio o ejecutar acciones Docker. No se creó socket en AMD ni se alteró ningún host.


## Contrato del helper privilegiado — frontera de confianza y alcance inicial (2026-12-14)

Consultar también docs/HELPER_SECURITY_DESIGN.md antes de implementar cualquier componente privilegiado.

La API debe ejecutarse como usuario OS dedicado sin acceso al socket Docker ni pertenencia al grupo docker. El helper será un servicio separado; SO_PEERCRED identifica exclusivamente el UID del proceso API. El helper no debe confiar en actor/rol/permiso declarados por la API como identidad verificada. La API es la pasarela de autorización del usuario web; el helper reduce el impacto de su compromiso mediante operaciones cerradas y recursos registrados en una base root-owned independiente.

La primera allowlist propuesta cubre inspect, logs acotados, start, stop, restart y política de reinicio para contenedores registrados explícitamente. Cada operación vuelve a validar ID completo y existencia/identidad del recurso. El registro Docker actual, propiedad de la aplicación, no es suficiente como frontera de seguridad.

Quedan excluidos en esta fase Docker create/run, Compose up/down/recreate, exec, remove/prune, pull/update, montajes, dispositivos, privilegios, cambios de volúmenes/redes y cualquier operación de host. Crear contenedores y desplegar Compose continúan en el alcance del producto, pero requieren una especificación separada de validación de YAML, preview, rutas/volúmenes, capacidades, dispositivos, secretos, límites y rollback.

El ejecutor futuro usará argv fijo y ejecutable absoluto, sin shell, entorno mínimo, timeout, salida streaming acotada, inspección previa/posterior y auditoría helper-side. No se aceptará endpoint genérico de subprocess. No exponer rutas HTTP mutantes hasta que helper, permisos por operación, CSRF/TLS, confirmación, auditoría e idempotencia estén probados en aislamiento.


### Registro root-owned del helper — primera capa implementada (2026-12-14)

nova/core/helper_registry.py introduce un registro separado del registro de UI. Solo acepta IDs completos de 64 caracteres y metadatos obtenidos mediante inspector helper-side; revalida el timestamp de creación del contenedor en cada operación y rechaza recursos ausentes/reemplazados. El archivo SQLite y su directorio se validan por ruta, symlinks, propietario UID y permisos privados. En CI se usan directorios temporales del runner; la propiedad root real aún no se ha probado.

CI push #49330274502 y PR #49330285327 PASS: compileall, suite unitaria, smoke HTTP read-only, sintaxis JS y Bash en Ubuntu 24.04 / CPython 3.12.16. No hay aún inspector Docker conectado, daemon, servicio systemd, executor, auditoría/idempotencia helper ni mutaciones. No usar el registro actual como autorización hasta que el dispatcher del helper lo consulte.


### Ledger/auditoría del helper — implementación con CI FAIL (2026-12-14)

HelperRegistry incorpora ahora request ledger y eventos helper-side. Los request IDs se asocian a un fingerprint de operación/recurso/parámetros; los duplicados no se marcan como ejecutables y el resultado terminal se conserva. La auditoría registra UID/PID peer y datos estructurados mínimos, con triggers de protección UPDATE/DELETE.

Validación detenida: runs #49330966527 (push) y #49330983616 (PR) FAIL en el paso unitario. compileall PASS; smoke HTTP, JS y Bash omitidos. El resumen consultado no identifica la prueba concreta. No diagnosticar ni corregir sin autorización. No conectar todavía al dispatcher ni habilitar ejecución.
