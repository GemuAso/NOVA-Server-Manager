# NOVA Server Manager — Documento Maestro de Contexto

> Fuente de continuidad del proyecto. Actualizado: **2026-12-14**. La documentación registra decisiones y evidencia; el código, las pruebas y GitHub Actions determinan el estado real. No confundir implementado, probado en CI, reportado por el usuario y validado en un host.

## 1. Identidad y objetivo

NOVA Server Manager es un administrador modular de servidores Linux, terminal-first y headless, con interfaz web ligera en español. Debe descubrir, registrar y administrar servicios, diagnosticar/rediseñar conectividad con recuperación, consultar métricas/logs y gestionar respaldos/actualizaciones con aprobación.

- Repositorio: https://github.com/GemuAso/NOVA-Server-Manager
- Rama principal: `main`; licencia MIT; versión declarada `0.1.0-dev.1`.
- Plataformas iniciales: Ubuntu Server 24.04 LTS y Linux Mint 22.x.
- Arquitecturas objetivo: x86_64 y ARM64/aarch64. No declarar compatibilidad certificada sin pruebas por plataforma/arquitectura.
- Python privado mínimo 3.11. El instalador debe suministrar runtime y dependencias; no exigir ni modificar Python/pip del host.
- Distribución final exclusivamente mediante GitHub Releases y paquetes locales `.tar.gz`; no APT/DEB, PyPI ni repositorio de paquetes propio. Git no debe ser requisito del servidor final.
- Paquete de carga: CPython privado, aplicación, dependencias y licencias. Bootstrap de confianza separado por arquitectura, con OpenSSL temporal y clave pública anclada. Manifiesto y firma detached verifican paquete antes de extraer/ejecutar. Online y offline deben producir la misma instalación.
- Rutas objetivo: aplicación/runtime `/opt/nova`, configuración `/etc/nova`, datos `/var/lib/nova`, logs `/var/log/nova`.

## 2. Decisiones y principios operativos

- LAN-first y offline-capable tras descargar componentes. Sin exposición WAN por defecto, sin apertura de puertos del router ni dependencia de Tailscale, MagicDNS, Serve, Funnel o dominios.
- Docker, Tailscale, NetworkManager, Netplan, systemd-networkd, nftables y otras integraciones son opcionales.
- No asumir hardware, interfaces, IPs, subredes ni topologías específicas.
- NOVA no debe ser dependencia de los servicios que administra: si NOVA cae, Docker, systemd y aplicaciones siguen funcionando.
- No modificar configuraciones existentes de red, firewall, Docker, systemd o aplicaciones sin autorización explícita.
- Descubrimiento ≠ registro explícito ≠ autorización para administrar.
- Backend/API sin privilegios. Mutaciones futuras requieren autenticación/autorización, helper privilegiado separado por socket Unix, allowlist estricta, identidad del peer, validación, timeout y auditoría. No shell arbitrario ni argumentos libres.
- No ampliar grupo Docker, sudoers, permisos, firewall o configuración de host para facilitar desarrollo.
- Red: primera fase read-only. Cualquier cambio futuro debe contar con respaldo y rollback temporizado independiente de FastAPI y Tailscale, prueba de conectividad y confirmación; si no hay recuperación garantizada, rechazar el cambio.
- No ejecutar pruebas mutantes reales sin aprobación explícita y plan de recuperación.

## 3. Arquitectura y alcance previsto

Arquitectura objetivo (no toda implementada): instalación nativa; FastAPI; SQLite/migraciones; frontend web ligero; usuario de sistema no privilegiado; helper administrativo separado; unidad systemd endurecida; instalador Bash idempotente y desinstalación segura. Docker no debe alojar el núcleo NOVA.

Módulos:
1. Panel general: host, CPU, memoria, almacenamiento, red, servicios registrados, alertas, eventos y logs.
2. Servicios: adaptadores systemd, Docker y Compose; descubrir sin registrar automáticamente; diferenciar estado actual y política de arranque. No ejecutar update/delete/recreate/down ni tocar volúmenes hasta disponer de autorización, backups y rollback.
3. Red: Wi-Fi/Ethernet, perfiles, DHCP/estática, prefijo, gateway, DNS, interfaces, rutas, conflictos y backends detectados dinámicamente. Sin mutaciones en la fase actual.
4. Tailscale/Docker: servicios LAN deben iniciar con Tailscale apagado; acceso Tailscale directo solo cuando autorizado. No fijar IP dinámica ni depender de Tailscale para arrancar Docker. Validar el tráfico real; UFW por sí solo no garantiza protección de puertos publicados por Docker.
5. Respaldos/logs/actualizaciones: retención propuesta 30 días configurable; separar configuración, deployment, sistema y datos voluminosos; espacio verificado; restaurar con backup previo y healthcheck; actualizaciones siempre aprobadas.
6. Seguridad: login obligatorio, roles, confirmación reforzada, auditoría, secretos protegidos y operaciones reversibles.

## 4. Instalador y confianza

- `install.sh` actual es preflight/desarrollo, no instalador productivo. `--check` y `--help` no instalan paquetes, crean usuarios/unidades ni modifican red/firewall/Docker.
- El instalador final no debe exigir Python, pip, Git, OpenSSL ni paquetes manuales del usuario. Runtime privado CPython y dependencias empaquetadas.
- Bootstrap de confianza separado; OpenSSL temporal incluido en bootstrap, no instalado globalmente ni requerido durante operación normal.
- Firma Ed25519 y SHA-256 sobre manifiesto/paquete. Clave pública anclada fuera del paquete autenticado. La confianza del bootstrap es distinta de la firma del paquete.
- Pendiente: demostrar build portable/estático de OpenSSL por arquitectura, formato final del manifiesto/firma, rotación de claves, distribución de bootstrap y verificación online/offline.
- No declarar implementación de instalador de producción, firma, paquete release ni rollback hasta disponer de código y pruebas.

## 5. Estado del repositorio y ramas

### Rama de desarrollo nativo
- `feature/native-dev-mode-clean`, basada directamente en `main`; PR #3 draft, no fusionar sin autorización.
- FastAPI y dashboard HTML de desarrollo; collectors read-only para sistema, red, servicios y Docker.
- `dev/run.sh` crea `.venv` con Python del host (solo atajo de desarrollo) e instala dependencias fijadas/hash desde `requirements-lock.txt`. No es el runtime del instalador.
- API/dashboard sin autenticación: bind obligatorio `127.0.0.1`, puerto de desarrollo 8766; no exponer a LAN/Internet.
- CI PASS: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/48999620197 y https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/48999706374 (Ubuntu 24.04 x86_64).
- Usuario reportó PASS en AMD Linux Mint 22.3 x86_64 el 2026-12-12: dashboard base cargó y presentó estado, ejecutado como usuario normal en loopback sobre commit `46983dd881712eda6b5ed22bb33ed0ce861df460`. Esto NO valida módulos administrativos, mutaciones, helper, instalador ni acceso Docker para operaciones.

### Rama administrativa base
- `feature/admin-modules-phase1`, basada en `feature/native-dev-mode-clean`; PR #4 permanece sin fusionar y no debe modificarse ni fusionarse sin autorización.

### Rama activa de frontend y siguiente desarrollo
- Rama de trabajo: `feature/admin-modules-frontend-readonly`, creada desde `feature/admin-modules-phase1`.
- PR #6 Draft hacia `feature/admin-modules-phase1`: https://github.com/GemuAso/NOVA-Server-Manager/pull/6. No fusionar sin autorización expresa.
- HEAD validado por CI: `d4f0146f6daecfa37de9fd382e30eb17f55e73e0` (documentación del PASS frontend).
- PR #4: https://github.com/GemuAso/NOVA-Server-Manager/pull/4. Abierto y draft, base `feature/native-dev-mode-clean`, head `feature/admin-modules-phase1`. El head incluye actualizaciones documentales posteriores al run #44; consultar GitHub para el SHA vigente. No fusionar sin permiso.
- Diseño: `docs/ADMIN_MODULES_DESIGN.md`. Descubrimiento, registro y autorización separados. Adaptadores actuales read-only.
- systemd: inventario, detalle y logs vía `nova/core/systemd.py`; endpoints `GET /api/systemd/units`, `GET /api/systemd/units/{unit}`, `GET /api/systemd/units/{unit}/logs`. Validación estricta de nombres; sin mutaciones.
- Docker: `nova/core/docker.py`; inventario de contenedores activos/detenidos, estado, puertos, imagen y labels Compose; sin cambios de socket/grupo/permisos ni mutaciones.
- Red: `nova/core/network.py`; interfaces/direcciones/rutas vía `ip -j`, backends, perfiles NM sin secretos, detección Netplan/systemd-networkd y DNS. Endpoint `GET /api/network/diagnostics`; dashboard read-only. Comandos fijos, sin shell, timeout y límite de salida.
- CI Docker read-only PASS: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49001816481.
- CI systemd read-only PASS: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49001587376 y https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49001610763.
- CI red inicial FAIL run #27: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49002942044. De 17 tests, 1 FAIL: el mock de `glob.glob` devolvía el mismo YAML para `*.yaml` y `*.yml`. Se corrigió el mock en commit `6c27be7acafe039933e5e2e91267642f3ecf75ef`; no se modificó producción por ese fallo.
- Workflow: filtro push actualizado en `43c6871775ba506555690ecb7c08d5e5c34d4803`; después se corrigió filtro pull_request en `3214e99bec902350c4d03b4c0d0f6e37a983c212`.
- Revalidación integrada PR #4 CI run #38 PASS: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49003583636. Ubuntu 24.04 x86_64; instalación de dependencias, compileall, pruebas unitarias, smoke HTTP (incluido `/api/network/diagnostics`) y sintaxis launcher finalizaron correctamente.
- Se conserva run #27 FAIL como antecedente; run #38 PASS no lo borra. El PASS acredita CI read-only, no cambios reales de red, rollback, mutaciones, helper ni comportamiento en AMD.
- Validación manual de módulos administrativos en AMD: pendiente. No se debe pedir al usuario ejecutar comandos de servidor para funciones que deben pertenecer al instalador.

### Workflow de desarrollo incorporado a main — PR #5 fusionado
- PR #5: https://github.com/GemuAso/NOVA-Server-Manager/pull/5. Cerrado y fusionado mediante Merge Commit tras autorización expresa del usuario.
- Merge commit: `14f63088a3dc25729e1890a4788ca75adbe7b876`. El PR incorporó únicamente `.github/workflows/native-dev-smoke.yml` a `main`; no incorporó `nova/` ni los módulos administrativos.
- En la copia incorporada a `main`, el filtro de rutas excluye el propio archivo YAML para evitar que un cambio que solo añade el workflow dispare el smoke test sobre una rama sin la aplicación; se conserva `workflow_dispatch`. La copia del workflow que ya existe en `feature/admin-modules-phase1` conserva sus filtros originales.
- Runs #39/#40 fallidos anteriores: se conservan como antecedentes. La causa fue ejecutar el workflow sobre `main`, que todavía no contiene `nova/` ni los tests del modo de desarrollo. Run #40: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49004264238.
- La ejecución manual posterior se lanzó sobre `feature/admin-modules-phase1`, no sobre `main`: run #44 **PASS** https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49005619419.
- Run #44 probó commit `6895d1a43d441f02e8e9c7498b17854b2712058b`, evento `workflow_dispatch`, Ubuntu GitHub-hosted x86_64 y CPython 3.12.16: dependencias instaladas con `--require-hashes`; compilación Python PASS; 17/17 pruebas unitarias PASS; arranque FastAPI y smoke HTTP de health, system, network, services, docker, overview, systemd units, network diagnostics y dashboard PASS; sintaxis de `dev/run.sh` PASS.
- Advertencias no bloqueantes observadas en logs: deprecación de `punycode` y aviso de que `actions/checkout@v4` y `actions/setup-python@v5` usan Node.js 20, que GitHub está retirando. No causaron fallo en run #44; revisar actualización de actions en una tarea separada.
- Alcance: run #44 acredita pruebas CI de desarrollo read-only en Ubuntu x86_64. No valida el instalador NOVA, runtime privado empaquetado, instalación offline, ARM64, Ubuntu Server headless, permisos Docker reales ni host AMD. Tampoco habilita operaciones mutantes.

### OpenSSL POC / PR #2
- PR #2: https://github.com/GemuAso/NOVA-Server-Manager/pull/2, draft, rama `fix/openssl-verifier-output-path`, no fusionar.
- OpenSSL 3.5.10 SHA-256: `809c73022dfbda5dc7c6c6908cb838d59cbbace61c02f4e6b5cbf0b3c456ca03`; huella primaria `B146647E45A7B33947AB226B2A2C87D161692D40`.
- CI x86_64/aarch64 PASS registrado; run #26: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/48997686628.
- Aún no hay clave oficial NOVA ni paquete/release firmado. Ed25519 probado con claves ad hoc; OpenSSL no es universalmente estático y depende de loader/libc. No fusionar.

## 6. Entorno AMD y límites de autorización

Entorno de validación: Lenovo IdeaPad S145-14AST, Linux Mint 22.3 Xfce, x86_64, 4 GB RAM. Host funcional con servicios existentes (Jellyfin, RustDesk, GameAP y otros). Tratarlo como producción y protegerlo.

Autorización vigente: solo ejecución temporal de desarrollo NOVA como usuario normal, en loopback y read-only. NO está autorizado:
- instalar NOVA productivamente;
- ejecutar como root o usar sudo;
- crear unidad systemd persistente;
- cambiar bind a LAN/Internet;
- modificar red, perfiles, DNS, firewall, Tailscale o router;
- cambiar socket/grupo Docker, contenedores o imágenes;
- reiniciar/parar servicios o el host;
- operaciones mutantes/privilegiadas o pruebas de rollback real.

No afectar servicios existentes. No publicar IP, SSID, usuario, rutas privadas ni datos del host en documentación pública.

## 7. Historial inicial de preflight y runtime

- 2026-12-04: prueba inicial `bash -n installer/detect_system.sh` y `bash install.sh --check` FAIL por sintaxis/detección de escritorio; corregida en `623608fb5cb6b3a50269d9012feca05e6973335b`.
- Reprueba Mint 22.3 x86_64 por SSH PASS para el alcance de preflight: escritorio instalado yes, sesión gráfica actual no; no se realizaron cambios. No certifica instalador.
- Python mínimo aprobado subió de 3.10 a 3.11. Host test disponía Python 3.12.3; el preflight no debe depender del Python del host.
- Prueba aislada CPython 3.12.16 python-build-standalone: descarga, SHA-256, relocación, venv privado, instalación de dependencias fijadas y pip check reportados PASS en el test de desarrollo. No equivale a instalador de producción ni a matriz de arquitecturas certificada.
- No se ha instalado NOVA productivamente ni se ha completado el instalador.

## 8. Reglas de ingeniería y continuidad

1. Antes de cambios materiales, inspeccionar rama, código, tests, workflow, historial y estado real. No asumir que documentos prueban implementación.
2. Cambios pequeños y coherentes; no refactorizar áreas ajenas.
3. Antes de cada prueba significativa, definir hipótesis, criterio PASS, plataforma/arquitectura, procedimiento, alcance y riesgos.
4. Registrar PASS/FAIL/INCONCLUSIVE/BLOCKED con commit, entorno, evidencia y limitaciones.
5. PASS: documentar y continuar si los prerrequisitos están satisfechos.
6. FAIL/INCONCLUSIVE/BLOCKED: detener esa línea, documentar y preguntar si el usuario autoriza diagnóstico/corrección o prefiere pausa. No corregir/reintentar ni implementar dependencias sin autorización.
7. Conservar fallos previos aunque una repetición posterior pase.
8. Distinguir: implementado; CI probado; reportado por usuario; validado en host. Nunca inflar el alcance.
9. El usuario ejecuta comandos del servidor. No pedir pasos manuales de servidor cuando la función corresponde al instalador.
10. No fusionar PRs, cambiar ramas, publicar releases ni tomar decisiones irreversibles sin permiso.
11. No guardar secretos ni información identificable del host.
12. No crear comandos shell arbitrarios ni ampliar privilegios.

## 9. Documentos normativos

- `AGENTS.md`: instrucciones permanentes para agentes.
- `docs/PROJECT_CONTEXT.md`: este Documento Maestro.
- `docs/ROADMAP.md`: hitos y backlog.
- `docs/DOCUMENTATION_STANDARDS.md`: registro de pruebas, estados y flujo de continuidad.
- `docs/INSTALLER_DESIGN.md`: instalador y distribución.
- `docs/ADMIN_MODULES_DESIGN.md`: systemd, Docker/Compose y red.
- `docs/DEV_MODE.md`: modo desarrollo nativo.
- `docs/BOOTSTRAP_AND_PACKAGE_FORMAT.md`: bootstrap, confianza y formato de paquete.

Actualizar los documentos afectados en el mismo cambio lógico. No registrar comandos rutinarios; sí decisiones, resultados significativos, fallos y bloqueos.

## 10. Protocolo de continuidad

### `/INICIAR_NOVA` o módulo de inicialización pegado
- Leer este documento, `AGENTS.md`, roadmap y diseño técnico activo; contrastar con repo, rama, código, tests y CI.
- No modificar nada ni proponer soluciones en la respuesta inicial.
- Responder con confirmación y fecha reales; si falta Documento Maestro, declararlo sin inventar.

### `/GUARDAR_NOVA`
- Consolidar sesión con el estado real del repositorio.
- Actualizar este documento, roadmap, AGENTS y estándares cuando estén afectados; actualizar diseño técnico si corresponde.
- Mover tareas completadas a historial; conservar fallos y dejar bloqueos/pendientes con enlaces y siguiente paso.
- No afirmar commit, CI, push o merge si no ocurrió.
- Responder únicamente con este Documento Maestro completo dentro de un solo bloque Markdown.
- No autoriza instalación, operaciones privilegiadas, cambios de red/Docker/systemd/firewall, releases ni merge.

## 11. Backlog y siguiente paso

1. Continuar el desarrollo read-only de módulos en `feature/admin-modules-phase1`, revisando código y tests antes de cada cambio. No implementar mutaciones sin completar el plano de seguridad.
2. Completar validación manual no destructiva de los inventarios read-only en AMD solo con procedimiento aprobado y sin alterar servicios; el CI run #44 no sustituye esa validación.
3. Diseñar autenticación/autorización y helper privilegiado antes de cualquier endpoint mutante.
4. Diseñar y probar rollback de red independiente de FastAPI/Tailscale en entorno aislado antes de tocar un host real.
5. Completar y validar instalador privado/runtime, bootstrap, OpenSSL, paquetes online/offline, firma y releases. No interpretar el Python del runner de CI como validación del runtime de instalación.
6. Validar Ubuntu Server 24.04 headless y matriz ARM64 antes de declarar compatibilidad inicial.

## 12. Registro de sesión — CI integrado de módulos administrativos (2026-12-12)

- Workflow: `Native development mode smoke tests`; run #44, ejecución manual `workflow_dispatch`: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49005619419.
- Rama/commit: `feature/admin-modules-phase1` / `6895d1a43d441f02e8e9c7498b17854b2712058b`.
- Entorno: runner Ubuntu GitHub-hosted x86_64; CPython 3.12.16 proporcionado al job por `actions/setup-python@v5`. Esto es una dependencia del entorno CI, no demuestra el aprovisionamiento del runtime privado del instalador.
- Resultado: **PASS**. Dependencias fijadas instaladas con hashes; `python -m compileall -q nova tests` PASS; `python -m unittest discover -s tests -p 'test_*.py' -v` ejecutó 17 pruebas y terminó `OK`; FastAPI inició en loopback y los endpoints de health, system, network, services, docker, overview, systemd units, network diagnostics y dashboard respondieron correctamente; `bash -n dev/run.sh` PASS.
- Alcance: validación automatizada integrada de adaptadores y API de consulta read-only en Ubuntu x86_64. No valida instalación en AMD, Docker daemon/permisos reales, mutaciones, helper privilegiado, rollback, instalador, distribución offline, ARM64 ni Ubuntu Server headless.
- Advertencias no bloqueantes: warning de deprecación Node.js 20 para actions checkout/setup-python y warning Node.js `punycode`; no alteraron la conclusión PASS.
- El historial previo FAIL de los runs #27, #39 y #40 se conserva; el run #44 es una revalidación separada y exitosa, no borra esos antecedentes.


## Actualización — frontend funcional read-only de módulos (2026-12-14)

- Rama aislada: `feature/admin-modules-frontend-readonly`, creada desde `feature/admin-modules-phase1`; no modifica `main`, PR #4 ni la rama base.
- Se separó el dashboard de `nova/api/main.py` en `nova/api/dashboard.html`, servido por FastAPI desde el mismo paquete y sin dependencias frontend adicionales.
- La interfaz incorpora navegación por Resumen, systemd, Docker/Compose y Red; consulta los endpoints existentes, muestra tablas/tarjetas legibles, filtros, paginación de systemd, detalle/logs de unidad, estado de Docker/daemon/CLI, agrupación Compose y diagnóstico de interfaces/rutas/DNS/backends.
- Se conectó el parámetro `offset` del endpoint `GET /api/systemd/units` al adaptador existente; antes el adaptador admitía paginación pero la ruta API no exponía el offset.
- La UI usa `textContent` y nodos DOM para insertar datos del host; evita interpolar datos remotos en `innerHTML`. No añade endpoints mutantes ni acciones de start/stop/restart/enable/disable, cambios de red, cambios Docker ni permisos adicionales.
- Prueba nueva: `tests/test_dashboard_api.py` cubre el paso de limit/offset y los elementos principales del dashboard.
- Commits: dashboard `bcf7945e159ea8359e0e4669a4e901a4a256da80`; API `d92b53d4efee09e50e03413b7a5ca76297565549`; test `11548ac02868dd1372e991f2b77dabb867bd05e0`.
- CI push run #49300847499 está **in_progress** al momento de esta actualización: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49300847499. No declarar PASS hasta consultar el resultado final.
- Revisión de código: la UI previa era un único bloque HTML dentro de `main.py` y presentaba inventarios como JSON/texto bruto; los módulos nuevos no tenían una navegación operativa. Se observó además que Docker y network recortan stdout al límite configurado sin exponer una marca de truncamiento; mantenerlo como incidencia técnica para corregir antes de tratar los inventarios como completos.
- Estado de validación: CI PASS en run #49313343497 para commit `ad4873c6e6719ffddc0fa49a594a8981487c273b`; aún no probada visualmente en navegador real ni en el AMD. No se instaló ni ejecutó nada en el servidor.

- **Revalidación CI frontend:** PR #6 workflow run **49301097472 PASS** (14-12-2026): https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49301097472. Incluye instalación con hashes, compileall, **26/26 pruebas unitarias**, smoke HTTP de API/dashboard, `node --check` del JavaScript embebido y sintaxis del launcher Bash. Ejecutado en runner GitHub-hosted Ubuntu 24.04 x86_64; no es una prueba visual en navegador ni en el AMD.
- PR #6 creado como Draft contra `feature/admin-modules-phase1`: https://github.com/GemuAso/NOVA-Server-Manager/pull/6. Permanece sin fusionar; PR #4 y `main` no fueron modificados.


## 13. Prioridad funcional aprobada — 2026-12-14

El usuario aclaró que la necesidad principal es **Administrar contenedores Docker**, no administrar repositorios Git. No desarrollar un módulo Git para este objetivo.

La interfaz actual es observabilidad read-only: no permite todavía administrar los contenedores y proyectos que motivan el módulo. La prioridad pasa a Docker/Compose real: fiabilidad del inventario (incluido truncamiento explícito), registro selectivo, start/stop/restart/logs, política de reinicio, operaciones Compose acotadas y, posteriormente, respaldos, actualizaciones y rollback. Las actualizaciones/recreaciones requieren backup consistente y restaurable, conservación de imagen/digest y definición anterior, aprobación reforzada, healthcheck y rollback demostrado.

No exponer mutaciones hasta disponer de autenticación/autorización, helper allowlisted, confirmación explícita, auditoría y verificación posterior. Desarrollar y probar con mocks y recursos desechables; no operar sobre contenedores reales del AMD, especialmente Jellyfin. No ampliar permisos del socket/grupo Docker.

El panel Resumen debe mostrar porcentaje de batería, estado de carga y alimentación externa cuando haya telemetría válida. En equipos sin batería o con datos ausentes/inválidos, mostrar «No disponible» sin fallar el collector.

Siguiente secuencia: (1) corregir fiabilidad del adaptador Docker y salida truncada; (2) modelos/registro y operaciones de ciclo de vida con pruebas aisladas; (3) Compose y política de reinicio; (4) backup/update/rollback; (5) batería read-only. La rama de trabajo permanece `feature/admin-modules-frontend-readonly`; PR #6 Draft, sin merge. No tocar `main`, PR #4 ni contenedores reales del AMD.


## 14. Implementación inicial Docker/batería — 2026-12-14

- En la rama `feature/admin-modules-frontend-readonly`, el adaptador Docker informa si la salida de `docker ps` fue recortada por el límite de captura; diferencia ese caso del límite de paginación. La UI advierte sobre inventario incompleto.
- El collector de sistema añade lectura opcional de batería y alimentación externa desde sysfs. El resumen muestra porcentaje, estado y alimentación; si no hay batería o datos válidos, muestra «No disponible».
- Pruebas añadidas/ampliadas: truncamiento Docker y tres escenarios de batería (presente, ausente, capacidad inválida).
- Commits de código/tests principales: `d1036af2797dd3c8874c9e3bd3a1cf84d19eb954`, `4d8d6ea6d7b868d9abe888b304fca94313af67ff`, `af0c26927dbfe350ed6231a1c7207dca45be4d02`, `0538ce7d3615e60b03639101e70f80b72df1ad9f`, `a524caba58454857e0e3dabdb62d9f53a5f25ffc`, `c387e7eb13931f7f22781073bed265487956418e`.
- Documentación de alcance/estado: commit `5fb3d066632c8830be8a4272fc3e01eb464c6678`; roadmap actualizado en commit `0913b7131c74addf679f8779a9bb6cdfaebf78a8`.
- Estado: implementado en código y pruebas; **CI PASS** en run #49313343497 (31/31 pruebas y smoke HTTP). No se declara validación AMD ni funcionalidad mutante.
- No se ejecutaron pruebas ni comandos en el AMD. No se modificaron contenedores reales, red, servicios, permisos Docker ni instalación.


### Validación CI — 2026-12-14

- GitHub Actions run [#49313343497](https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49313343497): **PASS** para el commit `ad4873c6e6719ffddc0fa49a594a8981487c273b` en `feature/admin-modules-frontend-readonly`.
- Ubuntu 24.04.5, CPython 3.12.16; `compileall`, 31/31 pruebas unitarias, smoke HTTP de API/dashboard, sintaxis JavaScript y `bash -n dev/run.sh` aprobados.
- La ejecución valida la implementación read-only de truncamiento Docker y telemetría de batería. No prueba operaciones mutantes, Compose administrativo, backups/rollback, ni comportamiento en el AMD.
## 15. Registro explícito Docker y contratos de operaciones — 2026-12-14

Rama: feature/admin-modules-frontend-readonly. Se incorporaron dos archivos:
- nova/core/docker_admin.py: registro SQLite explícito de contenedores (alta idempotente, get/list/unregister), validación estricta de identidad y metadatos; planes inmutables para start/stop/restart, detalle, logs y política de reinicio.
- tests/test_docker_admin_contracts.py: pruebas simuladas para persistencia, idempotencia, baja del registro, validaciones, requisito de registro previo, argumentos fijos, límites y políticas permitidas.

Los planes no ejecutan comandos: no existe método de ejecución ni adaptador subprocess mutante. No se añadieron endpoints HTTP de escritura ni cambios en el dashboard. Las operaciones mutantes quedan etiquetadas con confirmación requerida, pero todavía no son utilizables hasta que existan autenticación/autorización, auditoría y helper allowlisted por socket Unix. No se ejecutó Docker ni se alteró ningún contenedor del AMD.

Decisión de producto incorporada: NOVA debe permitir registrar contenedores existentes, crear contenedores nuevos mediante asistente visual y desplegar proyectos Compose mediante asistente o importación de compose.yaml. La creación guiada debe cubrir imagen/tag o digest, nombre, puertos, variables/secretos, volúmenes, red, política de reinicio y límites de recursos, con revisión previa, confirmación, healthcheck y protección de datos persistentes. La creación y el despliegue Compose quedan para la fase posterior al plano de seguridad.

Validación CI: run #49315859586 PASS para commit `cd3e572e8db6f5a764e412ebf4c99d42b705f896` (Ubuntu 24.04 x86_64, CPython 3.12.16). Se ejecutaron 42/42 pruebas unitarias, compileall, smoke HTTP read-only, sintaxis JavaScript y Bash. El run valida el registro SQLite y los contratos mediante pruebas simuladas; no ejecuta Docker ni demuestra autenticación, helper, mutaciones, Compose o rollback. PR #6 continúa Draft y sin merge; main y PR #4 permanecen intactos.

### Evidencia CI del registro Docker — 2026-12-14

- Run #49315859586 PASS: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49315859586.
- Commit probado: `cd3e572e8db6f5a764e412ebf4c99d42b705f896`; runner Ubuntu 24.04 x86_64; CPython 3.12.16.
- 42/42 pruebas unitarias PASS (incluye 11 pruebas nuevas); compilación, smoke HTTP read-only, JavaScript y Bash PASS.
- No se ejecutaron comandos Docker mutantes ni pruebas en AMD. El PASS no habilita operaciones reales.
## 16. Primitivas iniciales de autenticación, autorización y auditoría — 2026-12-14

En la rama `feature/admin-modules-frontend-readonly` se añadió `nova/core/security.py` y `tests/test_security_primitives.py`.

Implementado:
- Usuarios SQLite con roles `admin`, `operator`, `viewer`; PBKDF2-HMAC-SHA256 de 600.000 iteraciones y salt aleatorio de 16 bytes. Las contraseñas no se almacenan en claro.
- Sesiones bearer opacas aleatorias; SQLite conserva solo SHA-256 del token. Expiración configurable dentro de 60–86.400 s, autenticación, revocación individual y revocación de todas las sesiones al cambiar contraseña o desactivar un usuario.
- Matriz explícita de permisos con denegación por defecto. Viewer: lectura; operator: lectura y ciclo de vida/política Docker; admin: además creación/Compose, usuarios, systemd, red y auditoría.
- Auditoría SQLite estructurada: actor, acción, tipo/ID de recurso, resultado, código de motivo e ID de solicitud. Campos acotados, sin blob libre de detalles; triggers impiden UPDATE/DELETE ordinarios.
- Validación estricta de usuario, contraseña, duración de sesión, alfabeto de token y campos de auditoría.

Los componentes no están conectados a FastAPI ni al módulo Docker. No existe login/logout HTTP, cookie, CSRF, rate limiting, bootstrap del primer administrador ni UI de usuarios. No se añadió helper, socket Unix, autenticación del peer ni ejecutor Docker. La API permanece read-only y no hay endpoints mutantes. Los triggers SQLite no constituyen inmutabilidad criptográfica ante un usuario que controle el archivo de base de datos.

### Evidencia CI de seguridad

- Run #49317381994 PASS para commit `108090011fdd9ee24a1e727da9c243c58eea2f3a`: 54/54 pruebas, Ubuntu 24.04 x86_64, CPython 3.12.16. Primera validación de las primitivas.
- Revalidación tras endurecer validación de tokens y campos de auditoría: run #49317627506 PASS para commit `8484f345f7f5ef40d80ea7b6f14dfc636057eadc`, 55/55 pruebas. Compileall, smoke HTTP read-only, sintaxis JavaScript y launcher Bash también PASS.
- Enlaces: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49317381994 y https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49317627506.
- Alcance: pruebas automatizadas en runner Ubuntu 24.04 x86_64; no son auditoría externa, no prueban despliegue seguro, cookies/CSRF/rate limiting, helper, socket, privilegios, daemon Docker real, AMD ni operaciones mutantes.

Próximo paso: diseñar bootstrap de administrador y ciclo de vida de cuentas; integrar autenticación HTTP con cookie segura/CSRF/rate limiting; después construir helper aislado con verificación de peer y allowlist. Mantener API read-only hasta terminar ambos planos.

## 17. Bootstrap inicial de administrador — implementación pendiente de CI (2026-12-14)

Se añadió a `AuthStore` el método `create_first_admin(username, password)`. La operación usa una transacción SQLite `BEGIN IMMEDIATE`, fija el rol `admin` y rechaza la creación cuando ya existe cualquier cuenta; la transacción serializa intentos concurrentes.

Se añadió `nova/security_cli.py` con el comando interactivo:
`python -m nova.security_cli bootstrap-admin --db /ruta/nueva/nova-security.sqlite3`

El comando:
- exige una ruta de base de datos que todavía no exista y un directorio padre existente;
- solicita usuario y contraseña por entrada interactiva; `getpass` oculta la contraseña y su confirmación;
- no incluye credenciales predeterminadas ni escribe secretos en el repositorio;
- aplica umask 077 durante la creación y ajusta el archivo SQLite a modo 0600;
- elimina la base recién creada si el bootstrap falla.

Se añadió `tests/test_security_bootstrap.py` para verificar creación del primer admin, rechazo de segunda ejecución, confirmación de contraseña, directorio padre e inputs inválidos.

**Límite:** esta entrega solo implementa el bootstrap de terminal. No conecta AuthStore a FastAPI; no añade login/logout HTTP, cookies, CSRF, rate limiting ni middleware de sesión. La API sigue read-only y no expone mutaciones. La ruta de base de datos debe ser elegida por el operador y el comando debe ejecutarse con la identidad de sistema que será propietaria de ese archivo.

**Validación:** pendiente de CI en el commit que contiene esta sección. No se ha ejecutado el comando en el AMD ni se ha creado allí una base de datos NOVA.

### Validación del bootstrap inicial — BLOCKED (2026-12-14)

- Código en rama: commit de implementación CLI 672a2b485b62d3910f21c012fabb656ddfd67cdb; pruebas añadidas en 2a1f45887cd45f2a82d0d4e756491158d37dbc8d; documentación de bootstrap en commits posteriores. HEAD de rama al registrar este bloqueo: f349a981a360e93873e82bcdbc91490fe55262ee.
- Procedimiento intentado: descargar el snapshot exacto del commit desde codeload.github.com para ejecutar compileall y python -m unittest discover -s tests -p 'test_*.py' -v en un entorno aislado.
- Resultado: BLOCKED antes de ejecutar pruebas. curl devolvió Could not resolve host: codeload.github.com; por la cadena set -e, ni compileall ni unittest se ejecutaron.
- Consulta de GitHub Actions para el commit no devolvió ejecuciones asociadas; el estado combinado de commit tampoco mostró checks. No hay evidencia de CI PASS.
- No se modificó ni instaló nada en AMD. No se ejecutó Docker, no se creó base de datos real y no se habilitó API autenticada.
- Estado del workstream: detener aquí hasta que el usuario decida si continuar el diagnóstico de CI/validación o dejar el bootstrap en este estado. No avanzar a integración HTTP ni helper.

### Reintento de verificación del bootstrap — CI PASS (2026-12-14)

La anotación BLOCKED anterior describe únicamente el intento de recuperar el snapshot por codeload.github.com y la primera consulta incompleta de runs; no fue un fallo de las pruebas. Se recuperó el registro existente de GitHub Actions y se verificó el resultado real:
- Run #49318969826 PASS para el commit de código `f349a981a360e93873e82bcdbc91490fe55262ee`.
- Run #49319155092 PASS para el HEAD documental `228c6c96c135c0393d01356f842a40424faf9036`.
- Evidencia del run #49319155092: Ubuntu 24.04.5, CPython 3.12.16, dependencias instaladas con hashes, `compileall` PASS, 60/60 pruebas unitarias PASS (incluidas las cinco pruebas de bootstrap), smoke HTTP de endpoints read-only PASS, sintaxis JavaScript PASS y `bash -n dev/run.sh` PASS.
- Enlace: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49319155092.
- Alcance: la ejecución se hace sobre el merge ref de PR #6 (código de la rama contra `feature/admin-modules-phase1`); valida bootstrap y suite actual en Ubuntu x86_64. No valida integración de login HTTP, CSRF, rate limiting, helper, Docker mutante, instalación ni comportamiento en AMD.
- Workstream de bootstrap: completado a nivel de código y CI. Se puede continuar con diseño/integración HTTP de autenticación, manteniendo API read-only y sin endpoints mutantes.

## 18. Integración inicial de autenticación HTTP — en desarrollo; validación FAIL (2026-12-14)

Se añadió integración opcional de sesiones HTTP en `nova/api/main.py`, activada solo cuando se configura `NOVA_AUTH_DB`. Sin esa variable, el modo desarrollo conserva su API read-only anterior y debe permanecer en loopback.

Código incorporado:
- Endpoints `GET /api/auth/status`, `GET /api/auth/csrf`, `POST /api/auth/login`, `POST /api/auth/logout` y `GET /api/auth/me`.
- Cookie de sesión `nova_session`: HttpOnly, SameSite=Strict, Secure por defecto, Path `/api`, TTL 1800 s. La opción `NOVA_COOKIE_SECURE=0` solo se contempla para desarrollo local HTTP; despliegues deben conservar Secure y TLS.
- Token CSRF doble cookie/header (`nova_csrf` / `X-NOVA-CSRF-Token`) y comprobación de Origin cuando se envía.
- Endpoints de observabilidad quedan protegidos por sesión cuando la autenticación está configurada. No se añadieron endpoints mutantes.
- Se añadió limitación persistente por combinación usuario/cliente; solo se persiste el hash del bucket, no el nombre ni la IP en claro. Umbral actual: cinco fallos por ventana de 15 minutos.
- Se añadieron eventos estructurados de login/logout a AuditLog.

Pruebas añadidas: `tests/test_api_auth.py` usa un harness ASGI pequeño sin añadir dependencias de test. `tests/test_security_primitives.py` añade cobertura del limitador persistente.

### Validación CI — FAIL (2026-12-14)
- Run #49320837310, evento pull_request, rama `feature/admin-modules-frontend-readonly`, commit de head `c59b4b76defdeca919c76f8ebf7621158e2d88be`; workflow ejecutó el merge ref del PR #6 en Ubuntu 24.04.5 / CPython 3.12.16.
- `compileall` PASS. Suite: 63 pruebas ejecutadas; una falló: `test_login_rate_limit_success_cleanup_and_persistence`, que esperaba bloqueo después de un solo fallo, aunque el umbral implementado es cinco. Smoke HTTP, JavaScript y Bash quedaron omitidos por `set -e` al fallar la suite.
- Run: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49320837310.
- No declarar integración HTTP validada. Workstream detenido tras FAIL; requiere decisión del usuario antes de corregir/repetir.
- No se ejecutó en AMD, no se configuró `NOVA_AUTH_DB` allí y no se cambió Docker, red, permisos ni servicios.

### Segunda ejecución automática tras el FAIL — FAIL (2026-12-14)

El commit siguiente ya estaba publicado cuando se detectó el primer fallo y GitHub Actions inició automáticamente otra ejecución; se conserva como intento independiente, no como autorización para continuar el workstream.
- Run #49320947400, evento push, head `069ef062dde0d7d9e5bf73c0b391e4dad21de7a4`; Ubuntu 24.04.5 / CPython 3.12.16.
- `compileall` PASS. Suite: 68 pruebas, un único fallo: vuelve a fallar `test_login_rate_limit_success_cleanup_and_persistence` con `AssertionError: 0 not greater than 0`, misma expectativa incorrecta de bloqueo tras un solo fallo. Las cinco pruebas nuevas de `tests/test_api_auth.py` sí aparecen PASS: sesión requerida en API, CSRF requerido, rechazo de Origin externo, cookie HttpOnly, rate limit HTTP a cinco intentos y logout/revocación.
- Smoke HTTP general, JavaScript y Bash omitidos porque unittest devolvió FAIL.
- Run: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49320947400.
- No se corrigió el test ni se inició otra ejecución manual. La línea permanece detenida y requiere decisión del usuario antes de corregir/repetir. La evidencia parcial de los cinco tests HTTP no valida la integración completa.

### Corrección de prueba de rate limit e integración HTTP — CI PASS (2026-12-14)

El usuario autorizó corregir la expectativa fallida y repetir la validación completa. Se modificó únicamente test_login_rate_limit_success_cleanup_and_persistence: ahora comprueba cuatro fallos sin bloqueo, el quinto activa el bloqueo de 900 s, la limitación persiste al abrir un segundo AuthStore sobre la misma SQLite y limpiar fallos elimina el bloqueo. La política de cinco intentos/15 minutos no se cambió.

- Commit de corrección: 5badc50692b8b12292422e34829ea1cdf72ccc2d.
- GitHub Actions run #49321443573 PASS: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49321443573.
- Entorno: GitHub-hosted Ubuntu 24.04.5 / CPython 3.12.16.
- Resultado: compileall PASS; 68/68 pruebas PASS; smoke HTTP de endpoints read-only PASS; sintaxis JavaScript PASS; bash -n dev/run.sh PASS.
- Los runs #49320837310, #49320947400 y #49320976602 fallidos previos permanecen como historial y no se reescriben. La causa de la prueba se corrigió en una nueva ejecución independiente.
- Alcance: CI no valida HTTPS/TLS real, proxy inverso confiable, limitación distribuida, pruebas de penetración, despliegue de cookies, helper, Docker mutante, AMD ni instalador.
- PR #6 sigue Draft, abierto y sin fusionar. main y PR #4 intactos. No se ejecutó nada en AMD ni se cambiaron contenedores, red o permisos.

Estado actual de autenticación: bootstrap CLI y endpoints HTTP opcionales implementados; login/logout/me/status/CSRF y protección de rutas read-only pasan pruebas CI. El helper Unix socket con SO_PEERCRED, separación de identidades/DB, revisión de configuración TLS/proxy y autorización por operación aún no están implementados. No hay endpoints mutantes y no se deben añadir antes del helper y su validación.

### Endurecimiento del rate limit HTTP por cliente — CI PASS (2026-12-14)

Tras la revalidación de autenticación, se detectó que el límite por combinación usuario/cliente podía evadirse alternando nombres de usuario y producir muchos buckets en SQLite. Se añadió un segundo bucket agregado por cliente, almacenado como hash, con 20 fallos en 15 minutos. El límite individual permanece en cinco fallos por usuario/cliente. La API comprueba ambos límites antes de autenticar y registra ambos contadores al fallar; una autenticación correcta limpia los dos buckets correspondientes. No se confía en X-Forwarded-For.

- Commit: `a89621d86e99a3159d7dc5fc2d0e6db133dfeb03`.
- CI run #49322218529 PASS: 70/70 pruebas; compileall, smoke HTTP read-only, JavaScript y Bash PASS en Ubuntu 24.04.5 / CPython 3.12.16.
- Nuevas pruebas: acumulación de 20 fallos entre nombres de usuario distintos desde un mismo cliente; respuesta HTTP 429 en el intento siguiente; persistencia del bucket agregado en SQLite, aislamiento entre clientes y limpieza.
- Enlace: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49322218529.
- Límite: la identidad de cliente es `request.client.host`; detrás de proxy inverso, mientras no exista configuración de proxy confiable, los usuarios pueden compartir el bucket del proxy. No se deben aceptar cabeceras forwarded arbitrarias.
- No se realizaron cambios en AMD, Docker, red ni servicios.

### Autorización explícita por permiso en endpoints read-only — CI PASS (2026-12-14)

Se conectó la matriz default-deny `require_permission` a las rutas de lectura FastAPI: sistema/red/systemd requieren `system.read`, Docker requiere `docker.read` y el resumen requiere ambos permisos. La dependencia devuelve 403 ante falta de permiso y conserva el acceso loopback read-only sin sesión cuando NOVA_AUTH_DB no está configurada. Se añadió una prueba con rol viewer que verifica acceso permitido y que ambas rutas invocan el permiso correcto.

- Commit: `9e1203227fcc41ddb697eec4125b0defb25f9ab2`.
- CI run #49322604340 PASS: 71/71 pruebas, compileall, smoke HTTP read-only, JavaScript y Bash en Ubuntu 24.04.5 / CPython 3.12.16.
- Enlace: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49322604340.
- Límite: los permisos actuales de lectura se conceden a admin/operator/viewer; no hay endpoints mutantes ni se ha probado autorización de operaciones de escritura. La autorización de cada mutación deberá verificarse también en helper.

### Protocolo cerrado y primitivas SO_PEERCRED del helper — CI PASS (2026-12-14)

Se añadió `nova/core/helper_protocol.py` como capa de protocolo sin privilegios. Incluye `decode_request` con versión fija, JSON UTF-8 de máximo 4096 bytes, rechazo de claves duplicadas, campos exactos, request_id de 32 hex, allowlist de operaciones Docker, ID de contenedor validado, parámetros específicos para logs/política de reinicio y bandera de confirmación consistente con operación mutante. Los parámetros retornan como mapping inmutable.

Se añadieron `get_peer_credentials` y `verify_peer_uid`: exigen AF_UNIX, consultan Linux SO_PEERCRED, validan PID/UID/GID y comparan UID con allowlist explícita no vacía. Prueba con socketpair Unix real valida credenciales del proceso actual y rechazo de UID no autorizado.

- Commits: `0f4b24a9387fc70adbc5bf49a56c3fa99154f670` (protocolo) y `03f5635109f9a7043681e3230c9b0b84a397b302` (pruebas).
- CI run #49323205296 PASS: 81/81 pruebas; compileall, smoke HTTP read-only, JavaScript y Bash PASS; Ubuntu 24.04.5 / CPython 3.12.16. https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49323205296.
- **Límite:** no existe listener/socket de servicio, daemon helper, gestión de permisos/propiedad del socket, registro root-owned, cliente API-helper ni ejecución subprocess. No se usó Docker ni root. La bandera `confirmed` es una condición de protocolo enviada por la API, no prueba criptográfica de una interacción humana.
- **Límite de identidad:** SO_PEERCRED autentica el proceso/UID del cliente local, no al usuario web final. La API sigue siendo responsable de validar sesión, rol, permiso y confirmación. El helper futuro deberá registrar el UID del peer como identidad de proceso y no confiar en campos de actor declarados por la API. Debe aplicar su propia allowlist de operaciones y recursos registrados.
- No se modificó AMD, Docker real, red, permisos ni servicios.

### Primer intento de servidor helper Unix — FAIL (2026-12-14)

Se añadió `nova/core/helper_server.py` como esqueleto de servidor Unix no privilegiado, con allowlist explícita de UID, socket path absoluto, validación de directorio padre, modo 0600/0660, rechazo de paths existentes, lectura limitada, respuesta genérica y limpieza condicionada al inode del socket creado. Sin dispatcher, las solicitudes válidas responden `operation_unavailable`; no contiene ejecutor Docker.

- Run #49323861322 FAIL: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49323861322.
- Commit probado: `ae41c3e95c9e8e335a964dbf3d44fb845889db20`, Ubuntu 24.04.5 / CPython 3.12.16.
- `compileall` PASS. Unittest: 82 tests contados; 81 pasaron y `tests/test_helper_server.py` falló al importar con `NameError: name 'os' is not defined` en línea 2. El log no muestra fallos adicionales.
- Smoke HTTP, JavaScript y Bash quedaron omitidos por el fallo de unittest.
- Causa localizada en la carga del módulo de pruebas; no demuestra un defecto del protocolo ni del servidor. No se hizo corrección ni reintento.
- Workstream helper detenido según AGENTS.md hasta autorización del usuario para diagnóstico/corrección.
- No se instaló ni inició servicio, no se creó socket en AMD, no se ejecutó Docker ni se cambiaron host, red o permisos.

### Revalidación helper server tras corregir import — FAIL (2026-12-14)

Se corrigió únicamente la importación de `os` en `tests/test_helper_server.py` (commit `e600004c263250b26595235b050d6a0511e4e8b4`). La suite ya importa y ejecuta las pruebas del servidor.

- Run push #49324793290 FAIL: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49324793290.
- Run PR #49324813348 FAIL: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49324813348.
- En ambas, `compileall` PASS; unittest ejecutó 91 pruebas: 90 PASS y una ERROR. Falló `test_unauthorized_peer_is_closed_without_response`: `ConnectionResetError: [Errno 104] Connection reset by peer` al hacer `recv()` en el cliente después de que el servidor cerrara una conexión de UID no autorizado.
- Las comprobaciones HTTP, JavaScript y Bash posteriores quedaron omitidas por el error de unittest.
- Interpretación: el servidor no envía respuesta a un peer no autorizado, pero al cerrar el socket con datos entrantes pendientes, el kernel puede notificar RST al cliente en lugar de EOF limpio. No está decidido si el contrato de prueba debe aceptar cierre abrupto sin datos o si se debe implementar drenaje/cierre ordenado. No se realizó cambio adicional.
- Workstream helper detenido hasta autorización del usuario para resolver este segundo fallo y repetir CI.
- No se inició servicio privilegiado, no se creó socket en AMD ni se ejecutó Docker real.


### Resolución del cierre de peer no autorizado — CI PASS (2026-12-14)

Con autorización del usuario, se ajustó únicamente `exchange_once` en `tests/test_helper_server.py`: ahora tolera `ConnectionResetError` como variante de cierre del socket Unix cuando hay datos entrantes sin consumir, pero conserva todos los bytes recibidos. La prueba `test_unauthorized_peer_is_closed_without_response` sigue exigiendo respuesta vacía; cualquier byte enviado al peer no autorizado hace fallar la prueba. El comportamiento del servidor no cambió.

- Commit: `8bea471d43928b7fa14312a82046b972a21db3a2`.
- CI push #49326292953 PASS y PR #49326307675 PASS: suite de pruebas, compileall, smoke HTTP read-only, JavaScript y Bash completados correctamente en Ubuntu 24.04.5 / CPython 3.12.16.
- Se resuelve la pausa causada por el error de expectativa de cierre. Esto valida el esqueleto no privilegiado y sus pruebas; no habilita un daemon privilegiado, dispatcher Docker, endpoints mutantes ni despliegue en AMD.
- No se modificó `nova/core/helper_server.py`, no se creó socket en AMD, no se ejecutó Docker real ni se cambiaron red, permisos o servicios.


## 15. Contrato de seguridad del helper privilegiado — diseño (2026-12-14)

Se añadió docs/HELPER_SECURITY_DESIGN.md como contrato previo a implementar el helper de producción. Define tres identidades separadas: usuario web autenticado, proceso API dedicado y helper root-owned. SO_PEERCRED acredita el proceso/UID local, no al usuario web. La API sigue siendo la pasarela de autorización; si se compromete, puede invocar el conjunto de operaciones concedidas a su UID. El helper limita ese impacto con allowlist cerrada, registro de recursos root-owned y validación independiente. No debe afirmar que puede probar qué persona confirmó una operación.

La arquitectura propuesta mantiene API sin acceso a /var/run/docker.sock ni grupo docker; helper separado como servicio systemd; socket en directorio root-owned no escribible por API; datos, registro y auditoría del helper separados de la DB de la API. La identidad API debe ser un UID dedicado y no-login, y el helper debe fallar cerrado ante configuración/permisos inesperados.

Primera fase del helper: inspect, logs acotados, start, stop, restart y política de reinicio para contenedores registrados explícitamente. Se excluyen create/run, Compose up/down/recreate, exec, remove/prune, pull/update, operaciones generales de volúmenes/redes, mounts, dispositivos y cambios de host. Create y Compose siguen siendo requisitos funcionales del producto, pero necesitan una fase y modelo de seguridad separados debido al acceso de host que pueden conceder.

El registro SQLite actual de Docker pertenece a la aplicación y no es una frontera de seguridad. El helper necesita registro propio root-owned, registro explícito tras consultar el daemon, ID completo e inmutable y revalidación en cada operación. El ejecutor futuro usará ejecutable absoluto y argv fijo, sin shell, entorno mínimo, timeout, captura streaming acotada, verificación posterior y auditoría. Los request IDs de mutación deberán prevenir dobles ejecuciones por reintento.

**Estado real:** solo existe parser/protocolo, SO_PEERCRED y esqueleto no privilegiado. No existen aún servicio systemd, ejecutor, registro root-owned, auditoría helper, cliente API ni rutas mutantes. El diseño no autoriza instalación en AMD ni cambios de Docker/host. PR #6 sigue Draft, no fusionado.


### Registro protegido del helper — implementación y CI PASS (2026-12-14)

Se añadió nova/core/helper_registry.py como almacén distinto del registro UI DockerRegistry. El registro requiere un ID Docker completo de 64 caracteres y recibe metadatos únicamente desde un inspector inyectado del helper. Guarda ID, timestamp de creación, nombre e imagen; rechaza discrepancia de ID y conflictos de timestamp. verify_registered vuelve a consultar el daemon en cada operación y deniega recursos ausentes/no registrados o con identidad de creación diferente. unregister elimina solo el registro de NOVA.

La base SQLite requiere ruta absoluta, directorio padre real sin symlink, UID propietario esperado, directorio privado sin permisos de grupo/otros y archivo regular modo 0600. El UID esperado por defecto es el UID efectivo del proceso; en producción el helper root deberá ejecutarse con directorio y DB root-owned. Esto no está desplegado ni probado como root.

Pruebas añadidas en tests/test_helper_registry.py para registro, metadata, ID completo, revalidación, identidad reemplazada, unregister, propietario, permisos y symlinks. CI push #49330274502 PASS y PR #49330285327 PASS: compileall, suite unitaria, smoke HTTP read-only, JavaScript y Bash en Ubuntu 24.04 / CPython 3.12.16. El workflow no ofrece en el resumen consultado un conteo de tests, por lo que no se afirma un número.

No existe todavía inspector Docker real en helper, servicio systemd, ejecutor, auditoría/idempotencia helper, cliente API ni rutas mutantes. No se probó Docker daemon ni se modificó AMD. PR #6 sigue Draft, sin merge.


### Libro de solicitudes y auditoría del helper — FAIL (2026-12-14)

Se amplió HelperRegistry con un ledger persistente de request IDs/fingerprints y eventos de auditoría helper-side. La intención es registrar cada solicitud antes de ejecutar, impedir reutilización de un ID con otro contenido, no reejecutar automáticamente solicitudes pendientes tras un reintento, conservar outcomes terminales y registrar peer UID/PID, operación, recurso, fase y resultado. Los eventos tienen triggers que impiden UPDATE/DELETE ordinarios; no son inmutabilidad criptográfica.

Commit: a6f5a43bf5c3387403d0b6a21cc2b63e4bf179ea. CI push #49330966527 y PR #49330983616: compileall PASS, suite unitaria FAIL; smoke HTTP, JS y Bash omitidos. El resumen de jobs no identifica el test ni la causa; no se ha hecho diagnóstico y no debe inferirse el motivo. La etapa queda detenida hasta autorización del usuario para inspeccionar logs y corregir/revalidar. No implementar executor, cliente API ni rutas mutantes mientras siga pausada.

El registro base de contenedores tuvo validación independiente PASS en #49330274502, #49330285327 y #49330572747. Ese resultado no cubre la nueva capa ledger/audit. No se ejecutó Docker real ni se cambió el AMD.
