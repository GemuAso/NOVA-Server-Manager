# NOVA Server Manager — Documento Maestro de Contexto

> Fuente de continuidad del proyecto. Actualizado: **2026-12-12**. La documentación registra decisiones y evidencia; el código, las pruebas y GitHub Actions determinan el estado real. No confundir implementado, probado en CI, reportado por el usuario y validado en un host.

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

### Rama administrativa activa
- Rama autorizada para continuar: `feature/admin-modules-phase1`, basada en `feature/native-dev-mode-clean`.
- PR #4: https://github.com/GemuAso/NOVA-Server-Manager/pull/4. Abierto, draft, base `feature/native-dev-mode-clean`, head `feature/admin-modules-phase1`, SHA `cb7dd5e8d20860f639a03b61c503185b5cdcba77`. No fusionar sin permiso.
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

### PR #5 — workflow en main, bloqueado
- PR #5: https://github.com/GemuAso/NOVA-Server-Manager/pull/5. Abierto, draft, base `main`, head `chore/add-native-dev-smoke-workflow-to-main`, SHA `e06c3db1dd2fd6c08bd0f998ccc2dc31d8144fac`. Solo añade `.github/workflows/native-dev-smoke.yml` (45 líneas). No fusionado.
- Objetivo: incorporar el workflow a `main` para exponer `workflow_dispatch`. El intento de copia directa no es válido todavía.
- Push run #39 FAIL: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49004254218.
- Pull request run #40 FAIL: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49004264238.
- Logs run #40: dependencias PASS; `compileall` reportó `Can't list 'nova'`; unittest ejecutó 0 tests y terminó exit code 5 (`NO TESTS RAN`); HTTP y launcher fueron omitidos. La base `main` no contiene `nova/` ni el conjunto de tests esperado por el workflow.
- Resultado: FAIL confirmado; la hipótesis de que bastaba copiar el workflow a main queda descartada. Mantener PR #5 draft. No corregir, reintentar ni fusionar sin autorización explícita del usuario.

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

1. **Bloqueado por decisión del usuario:** investigar/corregir PR #5. El fallo ya está documentado; esperar autorización antes de modificar/reintentar.
2. Continuar el desarrollo read-only de módulos en `feature/admin-modules-phase1`, después de revisar estado actual de código/tests. No implementar mutaciones.
3. Añadir validación manual segura de inventarios read-only en AMD solo cuando se defina un procedimiento que no altere servicios; no asumir que el PASS del dashboard base la cubre.
4. Diseñar autenticación/autorización y helper privilegiado antes de cualquier endpoint mutante.
5. Implementar estrategia de rollback de red independiente y probarla en entorno aislado antes de tocar host real.
6. Completar y validar instalador privado/runtime, bootstrap, OpenSSL, paquetes online/offline, firma y releases.
7. Validar Ubuntu Server 24.04 headless y matriz ARM64 antes de declarar compatibilidad inicial.
