# NOVA Server Manager — Contexto maestro del proyecto

> Documento de continuidad para desarrolladores y asistentes de IA. Debe mantenerse actualizado junto con el código. Distingue siempre entre decisiones aprobadas, trabajo planificado e implementación realmente verificada.

## 1. Identidad y propósito

**NOVA Server Manager** es un administrador modular de servidores Linux, con instalación desde terminal y operación mediante una interfaz web ligera. Debe poder instalarse y administrarse en servidores sin entorno gráfico (headless), desde otro equipo de la red.

El objetivo es ofrecer una consola central para descubrir, registrar y administrar servicios del servidor, gestionar conectividad de red, consultar métricas y logs, y realizar respaldos, actualizaciones y recuperaciones controladas.

- Repositorio: https://github.com/GemuAso/NOVA-Server-Manager
- Rama principal: `main`
- Licencia: MIT
- Versión actual declarada: `0.1.0-dev.1`
- Idioma principal de interfaz/documentación para el usuario: español.
- Estado: fase inicial de repositorio e identificación del sistema; NOVA todavía no es un producto instalable/operativo.

## 2. Objetivos de plataforma y portabilidad

Plataformas objetivo iniciales:
- Ubuntu Server 24.04 LTS.
- Linux Mint 22.x.

Runtime mínimo aprobado: Python 3.11 o superior, administrado privadamente por NOVA. El instalador selecciona el runtime compatible por sistema/base y arquitectura. La ausencia de Python o pip en el host no impide la instalación; NOVA proporciona runtime y dependencias y nunca modifica el Python del sistema.

Arquitecturas objetivo iniciales:
- x86_64.
- ARM64/aarch64.

Estos objetivos no equivalen a compatibilidad certificada: cada plataforma/arquitectura debe probarse antes de declararla validada. No ampliar la matriz oficialmente soportada sin pruebas.

Principios:
- No exigir escritorio, monitor, teclado ni sesión gráfica.
- No imponer requisitos de CPU, RAM, fabricante o modelo de hardware sin una necesidad demostrada.
- Detectar capacidades reales del sistema en tiempo de ejecución.
- No asumir nombres de interfaces, direcciones IP, subredes, gateways ni topologías concretas.
- Docker, Tailscale, NetworkManager, Netplan, systemd-networkd, nftables y otras integraciones son opcionales. Su ausencia no debe impedir instalar el núcleo de NOVA.
- El uso cotidiano debe poder continuar offline después de descargar/instalar los componentes requeridos.
- GitHub es el origen del código; Git no debe ser requisito del servidor final. Los releases deben proporcionar una experiencia de instalación autónoma: el usuario ejecuta el instalador y NOVA resuelve automáticamente runtime y dependencias.
- La distribución se realiza exclusivamente mediante GitHub Releases y paquetes locales descargados desde allí; no se mantendrá un repositorio APT/DEB, PyPI ni índice de paquetes propio.
- Cada release tendrá paquetes autónomos `.tar.gz` por plataforma/base y arquitectura. El mismo paquete podrá instalarse desde GitHub o desde un archivo local.
- El paquete de carga incluye runtime privado CPython, aplicación, dependencias Python y licencias. El manifiesto externo de release y su firma detached describen y autentican el paquete; el bootstrap separado contiene el instalador inicial, OpenSSL temporal y la clave pública anclada. La instalación no utiliza APT/PyPI para obtener dependencias de NOVA.
- Runtime y aplicación se alojan bajo `/opt/nova`, nunca en bibliotecas Python globales del sistema. Configuración, datos y logs se separan en `/etc/nova`, `/var/lib/nova` y `/var/log/nova`.
- Online y offline deben producir la misma instalación funcional.

## 3. Filosofía operativa y límites de seguridad

- LAN-first: acceso desde la red local y, cuando corresponda, acceso remoto privado mediante Tailscale.
- No abrir puertos en el router ni exponer NOVA a Internet por defecto.
- No usar Tailscale Serve, Funnel, MagicDNS ni dominios como requisito. El acceso directo por IP debe ser posible.
- Nunca alterar configuraciones existentes de red, firewall, Docker, systemd o aplicaciones sin autorización explícita.
- Toda operación sensible debe ser visible, explicable, autorizada y auditable.
- NOVA no debe ser una dependencia de los servicios que administra. Si NOVA se detiene o falla, los servicios administrados deben seguir funcionando de forma independiente.
- Aplicar mínimo privilegio: proceso web/API sin privilegios y ayudante privilegiado separado, limitado a acciones permitidas mediante socket Unix/lista blanca.
- Autenticación obligatoria para acceder al panel; autorización diferenciada para acciones críticas.
- No almacenar secretos en texto plano ni incorporarlos al repositorio.
- Separar descubrimiento de registro: detectar un servicio no significa que NOVA tenga autorización para administrarlo.
- No realizar actualizaciones, eliminaciones, restauraciones ni cambios de configuración automáticos sin aprobación.

## 4. Arquitectura prevista

Arquitectura objetivo, todavía sujeta a implementación y validación:
- Instalación nativa en el sistema, por ejemplo bajo `/opt/nova`; no usar Docker para alojar el núcleo de NOVA, para evitar dependencia circular.
- Backend: Python + FastAPI.
- Persistencia inicial: SQLite, con migraciones.
- Frontend web ligero.
- Integración con systemd para el ciclo de vida de NOVA.
- Usuario de sistema no privilegiado para ejecutar la aplicación.
- Helper privilegiado independiente y de alcance limitado para operaciones administrativas.
- Puerto web predeterminado propuesto: 8765, configurable.
- Instalador de terminal en Bash.
- Instalación idempotente y desinstalación segura.
- La caída o reinicio de NOVA no debe reiniciar ni detener servicios administrados.

No presentar estos elementos como implementados hasta que existan en el repositorio y hayan sido verificados.

## 5. Módulos funcionales previstos

### 5.1 Panel general
- Estado general del host, CPU, memoria, almacenamiento y red.
- Estado de servicios registrados.
- Alertas y eventos.
- Accesos a logs, respaldos y operaciones recientes.

### 5.2 Servicios y aplicaciones
Adaptadores iniciales:
- Docker.
- Docker Compose.
- systemd.

Podman puede evaluarse como integración futura.

Capacidades:
- Descubrir servicios existentes sin registrarlos automáticamente.
- Importar un proyecto Compose desde una ruta existente.
- Registrar contenedores existentes.
- Descubrir unidades systemd y permitir seleccionar cuáles administrar.
- Ficha común por servicio: ID interno, nombre, tipo, identificador externo, estado, política de inicio, acceso, logs y operaciones.
- Diferenciar estado actual de política de arranque.
- Para Docker, contemplar políticas `no`, `always`, `unless-stopped` y `on-failure`.
- Advertir que cambios en Compose pueden recrear contenedores.
- Antes de actualizar una imagen: consultar, informar, pedir aprobación, respaldar Compose/env/deployment, descargar y recrear conservando volúmenes, verificar healthcheck y ofrecer rollback.
- No prometer rollback offline si la imagen anterior no está disponible localmente o en un respaldo accesible.

Docker no es requisito para instalar ni ejecutar el núcleo de NOVA.

### 5.3 Red
Sección principal con:
- Wi-Fi: redes disponibles, conexión, perfiles, contraseña, DHCP/IP estática, prefijo/máscara, gateway, DNS, señal, estado y eliminación de perfiles.
- Ethernet: DHCP/IP estática, prefijo/máscara, gateway, DNS, estado de enlace, reinicio y diagnóstico.
- Diagnóstico: interfaces, direcciones, rutas, gateway, DNS y conectividad.
- Detección de solapamientos y conflictos de rutas/subredes.
- Abstracción por backend: NetworkManager cuando esté instalado; Netplan/systemd-networkd u otro backend compatible según el sistema.
- No exigir que todas las herramientas estén instaladas; detectar en tiempo de ejecución.
- No aplicar cambios de red sin autorización.

**Recuperación de cambios de red:** antes de aplicar una modificación potencialmente disruptiva, guardar la configuración anterior y preparar un rollback temporal independiente del backend web de NOVA y de Tailscale (por ejemplo, unidad/timer systemd). Si no se confirma que la conectividad se conserva dentro del plazo, restaurar automáticamente. Debe existir recuperación por consola/SSH. No depender de polling permanente.

### 5.4 Docker y Tailscale: requisito de conectividad
Problema que el diseño debe resolver: publicar un puerto Docker directamente sobre una IP Tailscale puede impedir que el contenedor arranque cuando Tailscale está apagado, porque esa IP no existe en ese momento.

Resultado requerido:
- Los servicios deben iniciar y funcionar por LAN con Tailscale apagado.
- Con Tailscale activo, deben poder ser accesibles por la IP Tailscale directa cuando esa sea la configuración autorizada.
- No fijar IP Tailscale dinámica en Compose ni depender de que Tailscale esté activo para iniciar Docker.
- Evaluar publicación en interfaces adecuadas y filtrado mediante firewall compatible con Docker (por ejemplo DOCKER-USER/nftables, según backend real).
- No asumir que reglas UFW por sí solas protegen puertos publicados por Docker; validar el camino real del tráfico.
- No abrir acceso WAN ni modificar el router.
- Probar Tailscale apagado/encendido, reinicio de Docker y reinicio del host.
- Descubrir la IP Tailscale dinámicamente; Tailscale es opcional.

### 5.5 Respaldos, restauración, logs y actualizaciones
- Retención predeterminada propuesta: 30 días, configurable (por ejemplo 60, 90, 180).
- Retención de logs predeterminada propuesta: 30 días, configurable.
- Separar respaldos de configuración (Compose/env/puertos/policies), deployment (imagen/digest/config runtime), configuración del sistema y datos voluminosos de aplicaciones (por ejemplo bibliotecas multimedia).
- Registrar fecha, servicio, versión anterior/nueva, tamaño, expiración, estado y posibilidad de rollback.
- Verificar espacio disponible antes de respaldar.
- Restauración: respaldar primero el estado actual, restaurar configuración, recrear cuando aplique y comprobar healthcheck.
- Integrar, cuando estén disponibles, logs de NOVA, Docker, journald, NetworkManager, Tailscale y aplicaciones.
- Preferir mecanismos nativos como logrotate, journald y rotación de logs Docker. No presentar rotación por tamaño/cantidad como retención exacta en días.
- Actualizaciones siempre bajo aprobación explícita.

### 5.6 Seguridad y roles
- Inicio de sesión obligatorio.
- Roles/permisos diferenciados para consulta, start/stop, red/firewall, actualización/restauración/eliminación.
- Confirmación reforzada para operaciones críticas.
- Registro de auditoría.
- Gestión segura de sesiones y secretos.
- Configuración de firewall reversible y con recuperación.
- Eliminar servicios solo con confirmación explícita y mostrando consecuencias.

## 6. Instalador y distribución

- Instalación desde terminal, compatible con servidor headless.
- Experiencia autónoma obligatoria: no pedir al administrador que instale manualmente Python, pip, FastAPI, Uvicorn ni herramientas de desarrollo.
- NOVA administra un runtime privado de Python >=3.11 dentro de su instalación. No depende del Python del sistema ni lo modifica.
- El instalador detecta plataforma y arquitectura, selecciona artefactos compatibles y verifica su integridad antes de instalarlos.
- El paquete offline incluye runtime, dependencias Python y todos los artefactos propios de NOVA necesarios para completar la instalación. El bootstrap de confianza se distribuye por separado para cada arquitectura; manifiesto y firma son activos separados de release. El modo online descarga estos activos desde GitHub Releases; la modalidad local usa los mismos archivos previamente descargados.
- `install.sh` se conserva como punto de entrada de desarrollo/preflight; el bootstrap de release será un artefacto independiente.
- El instalador final no debe requerir Git en el host.
- Preparar dependencias offline por distribución y arquitectura; un tarball del código por sí solo no garantiza instalación offline.
- Detectar distribución, versión, arquitectura, init y capacidades opcionales.
- No exigir Python ni pip en el host. El preflight solo comprueba SO/base, arquitectura, systemd y capacidades; no bloquea por ausencia de Python del sistema. La comprobación del runtime privado forma parte de la instalación.
- No instalar paquetes ni modificar el sistema durante la fase de diagnóstico.
- Instalación idempotente: volver a ejecutar no debe duplicar usuarios, servicios ni configuraciones.
- Desinstalación segura: explicar qué se elimina y preservar datos/configuración por defecto salvo instrucción contraria.
- No sobrescribir configuraciones preexistentes.
- Las operaciones privilegiadas futuras deben ser explícitas, auditables y limitadas.

## 7. Estado real del repositorio

Archivos iniciales creados en `main`:
- `README.md`
- `.gitignore`
- `LICENSE`
- `VERSION`
- `install.sh`
- `installer/detect_system.sh`
- `docs/ROADMAP.md`
- `docs/INSTALLER_DESIGN.md`

Estado de implementación:
- Existe un instalador preliminar con `--check` y `--help`.
- El detector intenta identificar distribución, versión, arquitectura, systemd y capacidades opcionales.
- La etapa actual es de solo lectura: no instala paquetes, no crea usuarios ni servicios, y no cambia red, firewall, Docker o servicios.
- La estructura inicial y los documentos existen en GitHub.
- No hay todavía aplicación FastAPI, frontend, base SQLite operativa, helper privilegiado ni instalador de producción.
- No se ha instalado NOVA en ningún servidor.
- No se han validado todavía los objetivos Ubuntu Server 24.04 ni Linux Mint 22.x mediante pruebas de aceptación.
- El 2026-12-04 se corrigió un error de sintaxis en la lógica de detección de escritorio (`623608fb5cb6b3a50269d9012feca05e6973335b`). La prueba posterior confirmó que el script se ejecuta correctamente.
- En la prueba repetida, `Escritorio instalado: yes` y `Sesión gráfica actual: no`. El usuario confirmó que la ejecución se realizó por SSH con la tapa del portátil cerrada. El resultado es coherente: el escritorio está instalado, pero la shell SSH no pertenece a una sesión gráfica activa.
- El diagnóstico general queda **probado en Linux Mint 22.3 x86_64 para el alcance de preflight**, no validado como instalador ni como compatibilidad completa.
- Decisión aprobada el 2026-12-04: elevar el runtime mínimo de Python de 3.10 a **3.11**. El equipo de prueba actual dispone de Python 3.12.3 y satisface el requisito. El preflight no debe exigir Python del host; debe seleccionar y verificar el runtime privado durante la instalación.
- La evaluación de versiones objetivo usa condicionales explícitos compatibles con `set -e`.


### Registro de pruebas — 2026-12-04

**Prueba inicial (antes de la corrección):**
- Entorno: Linux Mint 22.3, arquitectura `x86_64`, kernel `7.0.0-43-generic`; ejecución remota por SSH.
- Comandos: `bash -n installer/detect_system.sh` y `bash install.sh --check`.
- Resultado: FAIL por error de sintaxis en el detector. La versión inicial también había producido una detección inconclusa del escritorio.
- Acción: corregida la estructura del bloque de detección de escritorio y publicada en el commit `623608fb5cb6b3a50269d9012feca05e6973335b`.

**Reprueba posterior a la corrección:**
- Componente/commit: `installer/detect_system.sh`, commit `623608fb5cb6b3a50269d9012feca05e6973335b`.
- Entorno: Linux Mint 22.3, arquitectura `x86_64`, kernel `7.0.0-43-generic`, Python 3.12.3; portátil con entorno de escritorio instalado, tapa cerrada y terminal conectada por SSH.
- Comando reportado: `bash install.sh --check`.
- Resultado: PASS para ejecución del preflight. El comando terminó con `RESULTADO: diagnóstico completado. No se realizaron cambios.`
- Detección: escritorio instalado `yes`; sesión gráfica actual `no`; systemd disponible; NetworkManager, Netplan, Docker, Tailscale, nftables, iproute2 y Git disponibles.
- Interpretación: PASS para distinguir escritorio instalado de sesión gráfica activa en el escenario SSH probado.
- Alcance: **solo diagnóstico preliminar en este entorno**. No certifica instalación, funcionamiento de módulos, rollback de red ni compatibilidad completa.
- Pendiente: validar en Ubuntu Server 24.04 headless; añadir pruebas automatizadas de Mint/Ubuntu y releases fuera de matriz.

## 8. Hoja de ruta

1. **Etapa 0 — repositorio y detección:** estructura y diagnóstico read-only; validar el detector y documentar resultados en los dos sistemas objetivo.
2. **Etapa 1 — instalador base:** runtime/dependencias, estrategia offline, usuario no privilegiado, directorios, unidad systemd endurecida, idempotencia y desinstalación segura.
3. **Etapa 2 — aplicación base:** FastAPI, SQLite/migraciones, alta segura del administrador y puerto configurable.
4. **Etapas siguientes:** gestión Docker/Compose/systemd, módulo de red con rollback, Tailscale/firewall, métricas, logs, respaldos, actualizaciones, restauración y dashboard.

La hoja de ruta detallada y sus checks están en `docs/ROADMAP.md`.

## 9. Primer entorno de validación

Orden de validación acordado: continuar primero el desarrollo y las pruebas no destructivas en el entorno actual Linux Mint 22.3. La validación en Ubuntu Server 24.04 headless se pospone para una fase posterior y no bloquea el avance inmediato; seguirá siendo obligatoria antes de declarar validada la matriz inicial de plataformas.

El primer entorno previsto para pruebas es un equipo con Linux Mint 22.x y Docker ya instalado. Se usará como entorno de desarrollo/validación, no como molde de hardware para el producto.

Reglas:
- No instalar NOVA ni modificar servicios/red/firewall del equipo durante la etapa de definición y diagnóstico.
- El usuario ejecuta comandos en terminal y comparte resultados.
- Comenzar con pruebas de solo lectura.
- Antes de cualquier operación privilegiada o cambio persistente, explicar exactamente qué cambia, riesgos, recuperación y solicitar autorización.
- Más adelante se requiere validar también en una instalación limpia de Ubuntu Server 24.04 headless.

No incluir direcciones IP, SSID, credenciales ni datos privados del host en documentación pública.

## 10. Criterios de aceptación esenciales

- Instalar y operar en Mint 22.x y Ubuntu Server 24.04 headless.
- NOVA detenido/no disponible no afecta Jellyfin, Docker ni unidades systemd administradas.
- Docker y servicios LAN funcionan con Tailscale apagado; acceso Tailscale directo funciona cuando está activo.
- Cambios de IP fallidos ejecutan rollback sin depender de NOVA o Tailscale.
- Wi-Fi y Ethernet permiten perfiles y configuración DHCP/estática con recuperación.
- NOVA no deshabilita ni altera autostart de servicios sin autorización.
- Actualizaciones fallidas permiten rollback cuando el artefacto anterior está disponible.
- Retención de logs y respaldos respeta la política configurada.
- Recuperación administrativa por SSH/consola sigue disponible.
- No hay exposición WAN por defecto ni dependencia de cambios del router.

## 11. Cómo retomar el trabajo en una conversación nueva

Dar acceso al repositorio y usar una instrucción como:

> Valida el repositorio https://github.com/GemuAso/NOVA-Server-Manager. Lee primero AGENTS.md y después docs/PROJECT_CONTEXT.md, docs/ROADMAP.md y docs/INSTALLER_DESIGN.md. Inspecciona la rama main, el árbol de archivos, el estado real del código y el historial reciente. Distingue decisiones aprobadas, funciones implementadas y pruebas realmente ejecutadas. No asumas que el contenido de los documentos está implementado. No modifiques ni instales nada todavía. Entrégame un informe de estado, pendientes, riesgos y el siguiente paso recomendado.

Si el trabajo continúa desde un clon local, comprobar también `git status` y `git log -5 --oneline`: puede haber cambios locales no publicados que una sesión nueva o un clon limpio no verá.

## 12. Mantenimiento de este documento

Aplicar obligatoriamente `docs/DOCUMENTATION_STANDARDS.md`. Actualizar este contexto cuando cambien decisiones de producto, arquitectura, seguridad, compatibilidad, estado de implementación, resultados de pruebas o criterios de aceptación. Registrar siempre estado, plataforma, alcance y limitaciones. No incorporar secretos ni información privada del servidor.

**Prueba de runtime Python y entorno virtual — 2026-12-04**
- Entorno: Linux Mint 22.3 x86_64; Python del sistema 3.12.3; systemd 255.
- Procedimiento ejecutado por el usuario: creación temporal mediante `python3 -m venv`, consulta de versión de Python y pip dentro del entorno, e inspección de `sys.executable`, `sys.prefix` y `sys.base_prefix`.
- Resultado: PASS. El entorno virtual se creó y ejecutó correctamente; Python 3.12.3 y pip 24.0 estuvieron disponibles dentro de él; `sys.prefix` fue distinto de `sys.base_prefix`, confirmando el aislamiento.
- Limpieza: el directorio temporal bajo `/tmp` se eliminó mediante `trap`; no se instalaron dependencias ni se modificó Python global, usuarios, directorios del sistema o servicios.
- Alcance: prueba de capacidad de Python/venv en el entorno Mint actual. No valida todavía el manifiesto de dependencias, FastAPI, instalación offline, usuario de servicio ni instalador de producción.
- Próximo paso: definir y probar el manifiesto mínimo de dependencias y el mecanismo de adquisición offline, sin instalar todavía NOVA en el host.

**Decisión de compatibilidad Python — 2026-12-04**
- Estado: Aprobado.
- Requisito mínimo del runtime privado de NOVA: Python 3.11.
- Motivo: alinear el runtime con las versiones actuales de FastAPI y Uvicorn que requieren Python >=3.11; consultar metadatos publicados en PyPI antes de fijar versiones concretas.
- Efecto: el instalador proporciona y administra su propio runtime compatible. El preflight no exige un intérprete Python en el host. No debe instalar, actualizar ni sustituir el Python del sistema.
- Entorno actual de desarrollo: Linux Mint 22.3 con Python 3.12.3; satisface la versión mínima, pero las pruebas actuales utilizan el Python del sistema dentro de un entorno virtual temporal y no prueban aún el runtime empaquetado.
- Dependencias directas iniciales aprobadas y fijadas en `requirements.txt`: `fastapi==0.165.1` y `uvicorn==0.55.0`. Ambas versiones declaran Python >=3.11 en PyPI (consulta 2026-12-04). Se usa Uvicorn sin el extra `standard` para mantener mínima la superficie de dependencias; SQLite procede de la biblioteca estándar de Python (`sqlite3`).
- Estado: manifiesto directo y lock de versiones implementados. La instalación de dependencias se probó en un entorno virtual temporal; todavía no existe una aplicación NOVA que las consuma.
- Se añadió `requirements-lock.txt` con las 14 versiones exactas resueltas durante la prueba de Mint 22.3 x86_64 con Python 3.12.3. Este archivo fija versiones, pero todavía no contiene hashes y no demuestra compatibilidad de wheels en otras plataformas.
- Pendiente: incorporar hashes verificables al lock, comprobar resolución en el runtime empaquetado y ARM64, y construir/validar los paquetes GitHub Release por plataforma y arquitectura.


**Prueba de instalación de dependencias — 2026-12-04**
- Entorno: Linux Mint 22.3 x86_64, CPython 3.12.3; entorno virtual temporal bajo `/tmp`.
- Procedimiento reportado por el usuario: `python3 -m venv`, `pip install -r requirements.txt`, `pip check`, importación de FastAPI/Uvicorn y `pip freeze`.
- Resultado: PASS. Se instalaron FastAPI 0.165.1, Uvicorn 0.55.0 y sus dependencias; `pip check` respondió `No broken requirements found`; ambas librerías se importaron y reportaron sus versiones esperadas.
- Dependencias resueltas: annotated-doc 0.0.7, annotated-types 0.8.0, anyio 4.16.0, click 8.5.1, h11 0.16.0, idna 3.21, opentelemetry-api 1.45.3, pydantic 2.14.4, pydantic-core 2.50.5, starlette 1.10.0, typing-inspection 0.4.5 y typing_extensions 4.16.0.
- Limpieza: el entorno temporal se eliminó mediante `trap`; no se instalaron paquetes globales ni se modificó el sistema.
- Alcance: verifica la resolución e instalación de dependencias en Python 3.12.3 sobre x86_64. No verifica Python 3.11, ARM64, hashes, instalación offline, ni una aplicación FastAPI de NOVA.
- Lock de versiones: se creó `requirements-lock.txt` con las versiones observadas. No debe tratarse todavía como lock criptográficamente verificado porque no incluye hashes.
- Siguiente paso: construir el prototipo de runtime privado y el paquete autónomo local para Mint 22.3 x86_64.


**Decisión de distribución autónoma — 2026-12-04**
- Estado: Aprobado.
- Requisito: NOVA debe instalarse como un servicio convencional del sistema, sin preparación manual de dependencias por parte del administrador.
- El paquete/instalador debe proporcionar o descargar automáticamente un runtime privado Python >=3.11 y todas las dependencias Python requeridas por la aplicación.
- No se exige Python, pip, Git ni herramientas de desarrollo en el servidor final. El usuario tampoco instalará OpenSSL, curl/wget, compiladores, extractores ni herramientas auxiliares para NOVA: el bootstrap incluirá el transporte HTTPS, el verificador y el mecanismo de extracción que necesite. Solo se permiten requisitos base del sistema operativo, identificados y comprobados automáticamente. El Python del sistema permanece intacto.
- Se prepararán artefactos por plataforma/base compatible y arquitectura (x86_64 y ARM64). Online descarga artefactos oficiales versionados y verifica su integridad; offline contiene runtime y dependencias.
- Ambas modalidades deben producir la misma instalación y servicio systemd. Se permite depender de componentes base del sistema operativo necesarios para systemd y bibliotecas nativas; esas precondiciones deben documentarse y comprobarse automáticamente.
- Esta es una decisión de arquitectura, no una función implementada ni una compatibilidad validada. Pendiente diseñar el formato final de distribución, construir los artefactos y probar instalación limpia online/offline.

**Decisión de canal y formato de distribución — 2026-12-04**
- Estado: Aprobado para el primer prototipo.
- Canal único de distribución: GitHub Releases. No se creará repositorio APT/DEB, PyPI, índice de paquetes ni biblioteca externa para instalar NOVA.
- Formato inicial: paquete autónomo `.tar.gz` por plataforma/base y arquitectura. El mismo archivo puede descargarse desde GitHub o copiarse localmente para instalarlo sin conexión.
- El paquete de carga contiene aplicación, runtime CPython privado, dependencias Python y licencias. El bootstrap separado contiene el punto de entrada, OpenSSL temporal y clave pública; manifiesto firmado y firma detached son activos separados de la release. La instalación final no consulta APT/PyPI ni requiere Git/pip/uv.
- Los archivos de runtime y aplicación permanecen bajo `/opt/nova`; no se instalan módulos en bibliotecas Python globales del sistema. `/etc/nova`, `/var/lib/nova` y `/var/log/nova` se reservan para configuración, datos y logs.
- GitHub Releases permite hasta 2 GiB por activo individual; cada paquete deberá quedar por debajo de ese límite.
- Referencia para el prototipo: CPython 3.12.16, Python Build Standalone release 20261201. Artefactos publicados: x86_64 y aarch64 GNU/Linux, `install_only_stripped`. Los hashes exactos se registrarán en el manifiesto de construcción; no se consideran aún parte de un release NOVA.
- Estado real: el repositorio NOVA todavía no tiene releases ni paquetes instalables. La decisión no implica que el instalador esté implementado.


**Prueba de runtime privado y dependencias — 2026-12-04**
- Entorno: Linux Mint 22.3 x86_64; prueba temporal ejecutada por el usuario.
- Runtime: CPython 3.12.16 de Python Build Standalone, release `20261201`, variante `x86_64-unknown-linux-gnu-install_only_stripped`. El SHA-256 del artefacto descargado coincidió con el digest publicado por la release oficial.
- Procedimiento: descarga y verificación SHA-256; extracción y reubicación a otra ruta temporal; creación de un entorno virtual con el intérprete privado; instalación de `requirements.txt` bajo las restricciones de `requirements-lock.txt`; `pip check`; importaciones de `ssl`, `sqlite3`, FastAPI, Uvicorn, Pydantic y Pydantic Core; inspección de dependencias compartidas de `pydantic_core._pydantic_core` con `ldd`.
- Resultado: PASS. Python 3.12.16 funcionó desde la ruta reubicada; FastAPI 0.165.1, Uvicorn 0.55.0, Pydantic 2.14.4 y Pydantic Core 2.50.5 se instalaron e importaron; `pip check` no encontró dependencias rotas; `ldd` no reportó bibliotecas `not found`.
- Limpieza y seguridad: entorno ubicado en `/tmp` y eliminado mediante `trap`; no se utilizó `sudo`, no se instaló NOVA, no se modificó Python global ni se crearon usuarios, servicios o directorios persistentes.
- Alcance: prueba el runtime privado CPython 3.12.16 y el conjunto actual de dependencias en Mint 22.3 x86_64. No demuestra instalación offline porque pip mostró paquetes en caché; tampoco valida hashes de wheels, el paquete NOVA, ARM64, Python 3.11 ni Ubuntu Server 24.04.
- Siguiente paso: preparar un conjunto local de wheels con hashes y probar instalación con `--no-index --find-links` en un entorno temporal sin acceso a índices; después construir y probar el paquete autónomo `.tar.gz`.


**Prueba de instalación desde wheelhouse local — 2026-12-04**
- Entorno: Linux Mint 22.3 x86_64; CPython privado 3.12.16 de Python Build Standalone (release 20261201).
- Procedimiento reportado por el usuario: descarga y verificación SHA-256 del runtime; descarga de las dependencias fijadas a un wheelhouse local (14 archivos .whl); creación de un segundo entorno virtual independiente; instalación mediante PIP_NO_INDEX=1, --no-index y --find-links apuntando al wheelhouse.
- Resultado: PASS para instalación desde artefactos locales sin consultar índices. Se instalaron FastAPI 0.165.1, Uvicorn 0.55.0 y las dependencias transitivas; pip check respondió No broken requirements found; FastAPI, Uvicorn, Pydantic y Pydantic Core se importaron correctamente.
- Precisión del alcance: la fase de descarga del runtime y los wheels se ejecutó con conexión disponible y pip informó uso de caché. La prueba demuestra que la instalación desde el wheelhouse no consulta índices, pero no demuestra aislamiento físico de red ni una instalación completa del paquete NOVA.
- Integridad: se calcularon SHA-256 para los 14 wheels como inventario temporal; esos hashes todavía no están anclados en un lock/manifiesto obligatorio. No considerar esto una verificación criptográfica reproducible de los wheels.
- Limpieza: todo se ejecutó bajo /tmp y el trap eliminó los temporales. No se usó sudo, no se instaló NOVA ni se modificó Python global, usuarios, servicios o directorios persistentes.
- Próximo paso: generar un lock/manifiesto con hashes obligatorios y verificar la instalación local con validación de hashes; después integrar runtime, aplicación, wheels e instalador en el .tar.gz autónomo de GitHub Releases.


**Hash lock inicial de dependencias — 2026-12-04**
- Estado: hashes incorporados a `requirements-lock.txt` para los 14 wheels del wheelhouse generado por el usuario en la prueba de Linux Mint 22.3 x86_64 con CPython privado 3.12.16 (ABI cp312).
- Cada dependencia está fijada por versión y SHA-256 del wheel exacto obtenido. El archivo está preparado para usarse como lista completa de instalación con `pip --require-hashes -r requirements-lock.txt`; no debe combinarse con `requirements.txt` como si este último contuviera los hashes.
- Alcance: hashes de artefactos para CPython 3.12/cp312 sobre Linux x86_64. No cubre wheels de Python 3.11, ARM64/aarch64 ni otras plataformas. La futura matriz puede requerir varios hashes por dependencia o locks separados por objetivo.
- Estado de verificación: incorporados, todavía no verificados mediante una ejecución de `pip --require-hashes`. Pendiente probar descarga con hash obligatorio, instalación local con `--no-index --require-hashes` y rechazo de un wheel alterado.


**Validación estricta del lock con hashes — 2026-12-04**
- Entorno: Linux Mint 22.3 x86_64; CPython privado 3.12.16 de Python Build Standalone, release 20261201.
- El usuario actualizó el clon local con `git pull --ff-only`; el árbol estaba limpio antes de la actualización.
- Prueba positiva: se verificó el SHA-256 del runtime; `pip download --require-hashes --only-binary=:all:` obtuvo exactamente 14 wheels; un segundo entorno virtual instaló esos artefactos exclusivamente desde el wheelhouse con `PIP_CONFIG_FILE=/dev/null`, `PIP_NO_INDEX=1`, `--no-index`, `--find-links` y `--require-hashes`.
- Verificación: `pip check` informó `No broken requirements found`; FastAPI 0.165.1, Uvicorn 0.55.0, Pydantic 2.14.4 y Pydantic Core 2.50.5 se importaron correctamente.
- Prueba negativa: una copia modificada de un wheel, conservando un ZIP válido, fue rechazada por pip debido a discrepancia de hash.
- Resultado: PASS para descarga con hashes obligatorios, instalación local estricta y rechazo de artefacto alterado en el objetivo CPython 3.12/cp312 Linux x86_64.
- Alcance y limitaciones: la descarga inicial se realizó con conexión disponible y pip informó uso de caché; no demuestra aislamiento físico de red, paquete NOVA completo ni instalación offline en un host limpio. Python 3.11, ARM64/aarch64 y Ubuntu Server 24.04 siguen pendientes.
- Limpieza: los temporales se eliminaron mediante `trap`; no se usó sudo ni se modificaron el sistema, Python global, usuarios o servicios.
- Próximo paso: diseñar y construir en un directorio temporal el paquete autónomo `.tar.gz` para GitHub Releases, primero para x86_64, sin instalar NOVA en el host de desarrollo.


### Cambio del preflight — 2026-12-04

- Estado: implementado en el repositorio; pendiente de pruebas de aceptación.
- Decisión confirmada por el usuario: runtime de distribución CPython 3.12.16 (Python Build Standalone); la verificación del paquete exigirá firma digital y SHA-256.
- Se elimina del detector preliminar cualquier búsqueda, ejecución o comprobación del Python instalado en el host. El diagnóstico informa que Python del sistema no es requerido ni evaluado.
- El preflight conserva las comprobaciones de distribución/versión, arquitectura, systemd y capacidades opcionales. La disponibilidad de systemd y la arquitectura fuera de la matriz siguen siendo criterios existentes.
- La versión y funcionalidad del runtime privado se comprobarán durante la instalación del paquete, después de verificar autenticidad e integridad; este cambio no implementa todavía esa instalación.
- Alcance: el cambio afecta únicamente el diagnóstico read-only. No instala NOVA ni modifica Python, paquetes, usuarios, servicios, red, firewall o Docker del host.
- Pruebas pendientes: sintaxis Bash, ejecución del preflight en Mint 22.3 sin Python accesible en PATH y revisión del diff.


**Prueba del preflight sin Python del host — 2026-12-04**
- Componente: `install.sh --check` y `installer/detect_system.sh`, código de `main` posterior al commit `bba9f2afd7c74bc73632d25e65b3ff3db447c9a7`.
- Entorno: Linux Mint 22.3 x86_64, systemd activo; ejecución remota por SSH, con componentes de escritorio instalados y sin sesión gráfica activa.
- Procedimiento: se creó un directorio temporal con enlaces simbólicos únicamente a herramientas de sistema requeridas; se ejecutó `PATH="$tmpbin" /bin/bash ./install.sh --check`, sin incluir ningún intérprete Python en el PATH. Para resolver un alias interactivo de `grep`, la segunda prueba obtuvo rutas ejecutables con `type -P`.
- Resultado: PASS. El diagnóstico terminó con código 0, detectó Linux Mint 22.3, x86_64 y systemd; informó `Runtime NOVA: privado` y `Python host: no requerido ni evaluado`; detectó componentes de escritorio y distinguió correctamente que la sesión SSH actual no era gráfica.
- Incidencia de la primera ejecución: el alias de shell `grep='grep --color=auto'` hizo que `command -v grep` no devolviera una ruta ejecutable para el PATH temporal. La prueba se repitió con `type -P` y finalizó correctamente. No fue un defecto del detector.
- Alcance: PASS para el preflight read-only en el objetivo Linux Mint 22.3 x86_64 y para la independencia del Python del host en esa prueba. No valida todavía el paquete NOVA, el instalador de producción, la aplicación ni Ubuntu Server 24.04.
- Seguridad: no se utilizó `sudo`; no se instaló NOVA ni se modificaron paquetes, Python, usuarios, servicios, red, firewall o Docker.


## Decisión de verificación criptográfica previa a la instalación — 2026-12-04

- Estado: **Aprobado como diseño**.
- El usuario aprobó utilizar OpenSSL para verificar la firma Ed25519 del manifiesto y el SHA-256 del paquete antes de extraer, instalar o ejecutar su contenido. Para respetar la instalación autónoma, OpenSSL debe venir incluido en el bootstrap confiable del instalador y ejecutarse temporalmente.
- OpenSSL será un requisito temporal del instalador, no una dependencia de ejecución de NOVA. Una vez instalado, el servicio debe funcionar con su runtime privado CPython y dependencias empaquetadas, sin invocar ni requerir OpenSSL para su operación habitual.
- El usuario final no deberá instalar OpenSSL ni ninguna otra dependencia adicional en el host, ni recurrir a APT/PyPI para completar la instalación. El bootstrap llevará su propio verificador OpenSSL; no lo instalará globalmente y no dejará una dependencia permanente. Si el verificador incluido falta, no es compatible o no puede verificar la firma, el proceso se detendrá de forma segura.
- La clave pública de confianza debe estar anclada en el punto de entrada confiable del instalador y ser independiente del paquete autenticado. No se aceptará como confiable una clave entregada únicamente dentro del mismo paquete.
- La versión/build portable o estática de OpenSSL, el comando exacto, el formato de firma/manifiesto, la estrategia de rotación de claves y el mecanismo de distribución confiable del bootstrap quedan pendientes de especificación y pruebas. También debe validarse que el verificador incluido funcione en x86_64 y ARM64 sin bibliotecas adicionales ausentes.
- Estado real: no existe todavía implementación de firma, verificación Ed25519, validación de manifiesto ni paquete NOVA firmado. Esta aprobación no constituye una prueba de seguridad.
- Restricción de avance: si una prueba de esta cadena falla, queda inconclusa o bloqueada, detener esa línea de trabajo y consultar al usuario antes de continuar; registrar el resultado y su decisión.

## Regla permanente de registro y avance de pruebas — 2026-12-04

El usuario establece que todo resultado significativo debe quedar registrado en los documentos necesarios, tanto si es satisfactorio como si no. Los resultados PASS deben registrarse con su alcance y limitaciones; ante FAIL, INCONCLUSIVE o BLOCKED, se debe pausar la tarea afectada, consultar si se continúa investigando o se deja hasta ese punto y documentar el resultado y la decisión. No se debe avanzar sobre una premisa fallida o no demostrada.


## Diseño del bootstrap confiable y política de pruebas — 2026-12-04

- Documento técnico: [BOOTSTRAP_AND_PACKAGE_FORMAT.md](BOOTSTRAP_AND_PACKAGE_FORMAT.md).
- Estado: diseño en desarrollo; no existe todavía bootstrap, OpenSSL empaquetado, manifiesto firmado, firma Ed25519, verificación del paquete ni extracción segura implementados.
- El bootstrap es un activo separado por arquitectura. Contendrá el punto de entrada, el verificador OpenSSL portable/estático y la clave pública de release anclada. El usuario no instala OpenSSL ni herramientas adicionales en el host; el verificador se ejecuta temporalmente y no queda como dependencia del servicio NOVA.
- OpenSSL upstream distribuye fuente y no proporciona binarios oficiales Linux listos para incorporar. Se evaluará construirlo desde fuente oficial, con artefactos reproducibles por arquitectura y sin dependencias dinámicas no disponibles. La hipótesis de build estático/musl debe demostrarse mediante pruebas; no se declara resuelta.
- El paquete se describe mediante manifiesto UTF-8 versionado y firmado como bytes exactos con Ed25519. El manifiesto firmado cubre, como mínimo, versión, target, arquitectura, nombre, tamaño y SHA-256 del paquete. La firma se valida antes de interpretar el manifiesto o extraer el paquete.
- La autenticidad inicial del bootstrap es distinta de la autenticidad del paquete. Online se considera inicialmente HTTPS de GitHub como raíz de confianza de transporte, con el riesgo residual de compromiso de cuenta/repositorio. Offline requiere huella autenticada por un canal independiente o mecanismo equivalente antes del primer release. No se afirma que la firma del paquete autentique el bootstrap.
- Los paquetes online y offline deben pasar por la misma verificación y producir el mismo resultado. La instalación no debe instalar ni modificar OpenSSL del sistema.
- La regla de pruebas se concreta como una puerta obligatoria: antes de cada prueba significativa se definen hipótesis, criterios PASS, plataforma/arquitectura, procedimiento, alcance y riesgos. PASS se registra con evidencia y limitaciones y permite avanzar cuando los prerrequisitos estén satisfechos. FAIL, INCONCLUSIVE o BLOCKED detiene la línea afectada; se registra y se pregunta al usuario si autoriza continuar con diagnóstico/corrección o prefiere dejarla en pausa. No se ejecutan pruebas dependientes ni se implementan cambios basados en una premisa fallida sin esa autorización. Cada repetición conserva su propio registro.


## Prueba de concepto OpenSSL — estado inicial, 2026-12-04

- Se incorporaron `scripts/build_openssl_verifier.sh`, `tests/bootstrap/test_openssl_verifier.sh` y `.github/workflows/openssl-verifier-poc.yml` para construir OpenSSL 3.5.10 desde la fuente oficial, verificar SHA-256 y firma PGP upstream, y ejecutar pruebas Ed25519, SHA-256 y linkage en CI x86_64.
- PASS limitado: `bash -n` sobre copias temporales de los contenidos de ambos scripts recuperados del commit `f342b6433fc64a751d166dab1a283376ee327ce3`, en Debian 13 x86_64. Solo acredita sintaxis Bash; no valida los archivos en el runner ni su comportamiento.
- BLOCKED: el entorno aislado de esta sesión no pudo resolver `github.com` al intentar obtener el repositorio/fuentes. No se descargó ni compiló OpenSSL ni se ejecutaron las pruebas criptográficas o de linkage.
- CI: no se encontró ninguna ejecución de GitHub Actions para ese commit; no hay resultado funcional de CI. No se infiere por qué no se inició.
- No se instaló nada en el servidor del usuario ni se alteró su sistema. La línea queda bloqueada hasta disponer de un runner con acceso a las fuentes o de un entorno de prueba equivalente.
- No continuar con la integración del verificador hasta que el usuario decida reanudar la validación o dejarla pausada.


## Nueva línea de trabajo: ejecución nativa de desarrollo (2026-12-12)

El usuario aprobó cambiar la secuencia: antes de terminar el instalador, desarrollar y validar la funcionalidad directamente en su servidor AMD Linux Mint 22.3. Esta autorización cubre una ejecución temporal de desarrollo, no una instalación productiva ni modificaciones administrativas.

- Rama aislada: `feature/native-dev-mode-clean`, basada directamente en `main`; no incluye los cambios del PR #2 OpenSSL.
- El repositorio no tenía aplicación ejecutable: solo instalador preliminar read-only, detector, dependencias y POC OpenSSL.
- Se añadió API FastAPI y dashboard HTML de desarrollo, con collectors read-only para sistema, memoria, CPU, filesystem raíz, interfaces/rutas `ip -j`, servicios systemd activos y Docker/containers.
- Comandos externos: `ip address show`, `ip route show default`, `systemctl list-units`, `docker info` y `docker ps`; invocados sin shell, con timeout y límite de salida. No hay endpoints de mutación ni uso de sudo.
- Launcher `dev/run.sh`: usa Python 3.12 del host únicamente para crear un entorno virtual privado en `.venv`; instala dependencias desde `requirements-lock.txt` con hashes. Esto es un atajo de desarrollo, no el diseño del instalador de producción, que sigue obligado a suministrar CPython privado.
- Por defecto escucha solo en `127.0.0.1:8766`; no tiene autenticación, por lo que no debe exponerse a LAN/Internet. Acceso desde otro equipo mediante túnel SSH local.
- CI smoke test de la rama limpia pendiente de resultado; no declarar validación todavía.
- Ninguna prueba se ha ejecutado en el AMD. La primera prueba real pendiente es arrancar el modo desarrollo en loopback, como usuario normal, y comprobar health, dashboard y endpoints desde el mismo host o mediante túnel SSH. Registrar evidencia sin publicar IPs, SSID, usuario ni datos privados.
- No iniciar acciones de red, reinicios, escritura de configuración, administración Docker ni operaciones privilegiadas. No crear unidad systemd persistente. No cambiar el bind a `0.0.0.0`.


### Evidencia de la rama limpia de desarrollo

- Rama basada directamente en `main`: `feature/native-dev-mode-clean`; evita mezclar la POC OpenSSL/PR #2 con el desarrollo funcional.
- CI run inicial PASS: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/48999620197 (commit `83c0ae150690e9d090e93ca046743e7919380d40`).
- CI run HTTP ampliado PASS: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/48999706374 (commit `1a326d6a79ebffccba0422ce2fd227af2326f6bd`). Arrancó Uvicorn en loopback y verificó por HTTP health, system, network, services, docker, overview y dashboard, además de compileall, seis tests unitarios, instalación de dependencias con hashes y sintaxis Bash.
- Alcance limitado a Ubuntu 24.04 x86_64 CI. La validación del host AMD Linux Mint 22.3 aún no se ha ejecutado.


## 12. Módulos administrativos — diseño aprobado (2026-12-12)

Se inició una línea de trabajo separada en la rama `feature/admin-modules-phase1`, basada en `feature/native-dev-mode-clean`. El diseño normativo está en [ADMIN_MODULES_DESIGN.md](ADMIN_MODULES_DESIGN.md).

Orden aprobado:
1. systemd: descubrimiento, registro explícito y posteriormente operaciones controladas.
2. Docker/Compose: descubrimiento, registro explícito y posteriormente operaciones limitadas.
3. Red: diagnóstico read-only y, posteriormente, cambios transaccionales con rollback independiente.

La API de desarrollo actual carece de autenticación y helper privilegiado. Por tanto, no se habilitarán endpoints mutantes ni se expondrá el servicio a LAN. Las acciones privilegiadas requieren autenticación/autorización, helper separado de lista blanca, auditoría y pruebas específicas. No se modificará el grupo Docker, sudoers, firewall, servicios ni perfiles existentes durante el desarrollo de descubrimiento.

**Validación AMD del modo de desarrollo base (2026-12-12):** el usuario reportó que el dashboard carga correctamente y presenta información de estado en Linux Mint 22.3 x86_64, sobre el commit `46983dd881712eda6b5ed22bb33ed0ce861df460`, ejecutado temporalmente como usuario normal en loopback. Resultado: PASS reportado por el usuario para carga y presentación del dashboard. No valida módulos administrativos, acciones mutantes, instalador, helper ni acceso Docker para operaciones.

Estado de los módulos 1–3 al abrir esta línea: diseño documentado; implementación funcional pendiente. La rama de desarrollo no está fusionada y no se modifica `main` ni PR #3.


### CI — primer adaptador systemd (2026-12-12)

- Rama: `feature/admin-modules-phase1`; commit probado: `3b9e671c2159fe2ec691785c41ef05aed30dba4d`.
- Se añadieron consultas read-only de inventario de unidades, detalle y logs, con validación estricta de identificadores; no existen operaciones mutantes en este adaptador.
- GitHub Actions run #9: **FAIL** en el paso `Run read-only collector tests`; instalación de dependencias y compilación Python finalizaron correctamente. El paso HTTP posterior fue omitido por la falla previa.
- Evidencia: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49001199411.
- Causa raíz: no investigada todavía. De acuerdo con DOCUMENTATION_STANDARDS, detener esta línea hasta que el usuario autorice continuar con el diagnóstico/corrección o dejarla en pausa.
- No se ejecutó código ni prueba en el AMD para este adaptador; no se modificó ningún servicio real.


### Revalidación systemd read-only — PASS CI (2026-12-12)

- Diagnóstico del FAIL anterior: la validación de nombres permitía un identificador iniciado por guion (por ejemplo `-x.service`), que puede interpretarse como opción en lugar de recurso.
- Corrección: `validate_unit_name` rechaza explícitamente identificadores que comienzan por `-`; conserva la expresión regular y las pruebas de rutas/argumentos.
- Commit corregido: `352e1be74e53cbc3ab3520354df3b688d5eeeb1b`.
- CI push run #10: PASS — https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49001587376.
- CI pull_request run #11: PASS — https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49001610763.
- En run #11 finalizaron correctamente instalación de dependencias, compilación, pruebas unitarias (10 tests), inicio de API/validación HTTP y sintaxis del launcher.
- Alcance: valida CI en Ubuntu 24.04 x86_64 para el adaptador systemd de solo lectura y la API existente. No valida mutaciones, autenticación, helper privilegiado, persistencia, UI administrativa ni comportamiento en AMD.
- Se conserva el registro del FAIL inicial; no se sobrescribe. Siguiente paso: continuar el desarrollo read-only del módulo systemd, revisar cobertura y después integrar Docker discovery. No ejecutar operaciones mutantes en el AMD.


## 13. Protocolo de continuidad entre sesiones NOVA

Esta sección define dos atajos conversacionales para reducir la pérdida de contexto. Son instrucciones de flujo de trabajo del proyecto; no son comandos de terminal, no ejecutan código por sí mismos y no conceden permisos administrativos.

### 13.1 Inicialización — `/INICIAR_NOVA` o módulo pegado

**Detonante:** el usuario envía exactamente `/INICIAR_NOVA` o pega el módulo de inicialización.

**Qué implica:**
1. Limitar el contexto de trabajo al proyecto NOVA, sin mezclar proyectos ajenos.
2. Leer íntegramente este documento, `AGENTS.md`, `docs/ROADMAP.md` y los diseños técnicos relacionados con la tarea activa. Si se adjunta/pega el Documento Maestro, leerlo completo.
3. Contrastar la información con rama, commits, código, pruebas y CI actuales. El documento es contexto, no evidencia de que una función esté implementada.
4. No iniciar cambios, ejecutar pruebas ni proponer soluciones durante la respuesta de inicialización.
5. Confirmar la carga con el formato indicado abajo.

**Respuesta requerida:**

```text
✅ **Contexto de NOVA cargado y asimilado.**
📅 *Última actualización:* [fecha del Documento Maestro]
🎯 *Estado actual:* [estado real resumido en una línea]
📌 *Siguiente tarea a abordar:* [primera tarea pendiente del Backlog]

Estoy listo. ¿Procedemos con esta tarea o hay algo que ajustar primero?
```

Si el Documento Maestro no está disponible, no inventar fecha ni afirmar que se leyó; indicar brevemente qué fuente falta.

### 13.2 Consolidación — `/GUARDAR_NOVA`

**Detonante:** el usuario envía exactamente `/GUARDAR_NOVA`.

**Qué implica:**
1. Fusionar la información de esta sesión con el estado vigente del repositorio y el Documento Maestro; no copiar ciegamente datos antiguos.
2. Actualizar avances, decisiones aprobadas, arquitectura, código, resultados de pruebas y bloqueos. Mover tareas terminadas al historial y conservar en el backlog lo incompleto.
3. Actualizar la fecha con la fecha real de la sesión y mantener commits, enlaces CI, plataformas y alcances exactos.
4. Conservar fallos anteriores aunque una corrección posterior haya pasado. Diferenciar PASS de CI, prueba manual reportada por el usuario y validación real del host.
5. Actualizar los documentos de contexto/técnicos afectados en la rama autorizada, sin fusionar PRs ni alterar otras ramas.
6. Como respuesta conversacional, devolver únicamente el Documento Maestro completo dentro de un único bloque de código Markdown; no agregar despedida ni texto fuera del bloque.

**No implica:** instalar NOVA, ejecutar comandos en servidores, realizar operaciones privilegiadas, modificar red/firewall/Docker/systemd, crear servicios persistentes, cambiar permisos, publicar releases ni fusionar PRs. Cada una de esas acciones conserva su autorización independiente.

### 13.3 Precedencia y resolución de contradicciones

- Estos atajos organizan la continuidad; no anulan las reglas de seguridad, las autorizaciones explícitas, los estándares de pruebas ni las instrucciones de mayor prioridad.
- El código y las pruebas vigentes determinan lo implementado; los documentos registran decisiones, evidencia e intención.
- Si el contexto pegado contradice el repositorio, registrar la discrepancia y pedir aclaración cuando afecte una decisión. No sobrescribir silenciosamente decisiones más recientes.
- La fecha de actualización del Documento Maestro solo cambia cuando se actualiza realmente ese documento.


## 14. Diagnóstico de red read-only — implementación inicial y bloqueo CI (2026-12-12)

En la rama aislada `feature/admin-modules-phase1` se inició el módulo de diagnóstico de red.

**Archivos/funciones añadidos:**
- `nova/core/network.py`: collector read-only de interfaces, direcciones IPv4/IPv6, rutas, backends, perfiles NetworkManager y DNS.
- `tests/test_network_readonly.py`: pruebas con dobles para resultados JSON, backends opcionales, perfiles y DNS.
- `nova/api/main.py`: endpoint `GET /api/network/diagnostics` y panel de diagnóstico en el dashboard.

**Diseño de consulta:**
- Interfaces/direcciones/rutas: `ip -j`, salida JSON.
- NetworkManager: estado de unidad y perfiles limitados a nombre, UUID, tipo y dispositivo; nunca contraseñas.
- Netplan: detección del binario y nombres de archivos YAML; no lee ni modifica los archivos.
- systemd-networkd: detección de herramienta y estado de unidad.
- DNS: `resolvectl dns` con fallback de lectura a `/etc/resolv.conf`.
- Comandos fijos, sin shell, timeout y límite de salida.

**CI inicial — FAIL conservado como antecedente:**
- Pull request run #27: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49002942044
- Instalación de dependencias y `compileall`: PASS; pruebas unitarias: 1 FAIL de 17.
- Causa raíz confirmada: el mock de `glob.glob` devolvía el mismo archivo YAML para ambos patrones (`*.yaml` y `*.yml`). La implementación real consulta extensiones disjuntas; el fixture no modelaba ese comportamiento.

**Corrección autorizada y aplicada:**
- Commit de corrección de prueba: `6c27be7acafe039933e5e2e91267642f3ecf75ef`.
- El mock ahora devuelve el archivo YAML únicamente para `*.yaml` y una lista vacía para `*.yml`; no se modificó el collector de producción porque el defecto estaba en el doble de prueba.
- Commit de workflow: `43c6871775ba506555690ecb7c08d5e5c34d4803`.
- El workflow ahora observa `tests/**` (antes solo observaba `tests/test_readonly_collectors.py`) y añade una comprobación HTTP para `/api/network/diagnostics`.
- El PR #4 sigue abierto como draft, con base `feature/native-dev-mode-clean`; no se fusionó.

**Revalidación pendiente:** al contrastar el PR se detectó que el filtro `paths` del evento `pull_request` aún apuntaba al test antiguo, aunque el filtro `push` ya observaba `tests/**`; por ello, la corrección del test no disparaba CI por el PR. Se corrigió también ese filtro en commit `3214e99bec902350c4d03b4c0d0f6e37a983c212`. El PR sigue sin mostrar una ejecución nueva asociada al head actual. El workflow admite `workflow_dispatch`; debe lanzarse manualmente en la rama `feature/admin-modules-phase1` desde https://github.com/GemuAso/NOVA-Server-Manager/actions/workflows/native-dev-smoke.yml. Hasta que ese run termine en PASS, el módulo de red sigue sin validación CI.

**Estado:** corrección aplicada; pruebas y endpoint HTTP pendientes de revalidación CI.

**Seguridad/alcance:** no se ejecutó código en el AMD ni se alteró conectividad. No se ejecutaron `nmcli connection modify`, `netplan apply`, reinicios de red, cambios DNS, firewall o Tailscale. No existen endpoints mutantes.


## Registro de sesión y estado de CI — 2026-12-12

### Estado verificado de Pull Requests

- PR #4 — [Add safe administrative module foundations](https://github.com/GemuAso/NOVA-Server-Manager/pull/4): abierto, draft, base `feature/native-dev-mode-clean`, head `feature/admin-modules-phase1`, head SHA `cb7dd5e8d20860f639a03b61c503185b5cdcba77`. No fusionado. Mantener en draft; no fusionar sin autorización explícita.
- PR #5 — [ci: add native development smoke workflow to main](https://github.com/GemuAso/NOVA-Server-Manager/pull/5): abierto, draft, base `main`, head `chore/add-native-dev-smoke-workflow-to-main`, SHA `e06c3db1dd2fd6c08bd0f998ccc2dc31d8144fac`. Cambia únicamente `.github/workflows/native-dev-smoke.yml` (45 líneas añadidas). No fusionado. Mantener en draft.
- PR #5 se propuso para incorporar el workflow a `main` y exponer la opción de ejecución manual. La hipótesis no queda validada por el mero hecho de que el archivo esté en la rama del PR.

### Revalidación del módulo de red — CI PASS

- El workflow del PR #4 sí se ejecutó automáticamente sobre su head: run #38, resultado **PASS**.
- Evidencia: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49003583636.
- En Ubuntu 24.04 x86_64 completaron correctamente instalación de dependencias fijadas, compilación Python, pruebas unitarias, smoke HTTP de API/endpoints y sintaxis de `dev/run.sh`.
- Esta ejecución corresponde al head de PR #4 `cb7dd5e8d20860f639a03b4c0d0f6e37a983c212`? No: SHA exacto consultado en GitHub para PR #4 fue `cb7dd5e8d20860f639a03b61c503185b5cdcba77`; conservar el SHA del PR como referencia.
- Alcance: valida en CI el conjunto read-only incluido en esa rama, incluido el endpoint `GET /api/network/diagnostics`. No valida cambios reales de red, rollback, mutaciones, helper privilegiado ni comportamiento del host AMD.
- Se conserva el FAIL previo del run #27 y su corrección del mock y del filtro `pull_request`; el PASS #38 es una revalidación distinta, no borra el antecedente.

### PR #5 — CI FAIL y bloqueo

- Push run #39: **FAIL** — https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49004254218.
- Pull request run #40: **FAIL** — https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49004264238.
- En ambos runs: instalación de dependencias y paso de sintaxis finalizaron; el paso de pruebas unitarias falló, y los pasos HTTP y launcher quedaron omitidos.
- Logs del run #40: `python -m compileall -q nova tests` informó `Can't list 'nova'`; unittest ejecutó 0 tests y terminó con exit code 5 (`NO TESTS RAN`). La rama `main` base del PR #5 todavía no contiene la aplicación `nova/` ni el conjunto de tests que el workflow presupone.
- Interpretación: el workflow no es compatible con ejecutarse sobre `main` en su forma actual. Esto contradice la hipótesis de que bastaba copiarlo sin adaptar el alcance de los tests.
- Estado: **FAIL confirmado; línea PR #5 detenida**. No modificar el workflow, no reintentar ni proponer una corrección de implementación hasta que el usuario autorice continuar con diagnóstico/corrección.
- PR #5 permanece abierto y draft; no fusionar. El usuario no ha autorizado merge.

### Próxima tarea

1. Mantener PR #5 en draft y solicitar autorización antes de investigar/corregir el FAIL del workflow en `main`.
2. El módulo de diagnóstico de red read-only ya tiene PASS CI en el run #38 del PR #4; continuar únicamente con el siguiente paso planificado que no dependa de corregir PR #5.
3. No realizar pruebas mutantes ni cambios en el servidor AMD. La validación manual del host se limita al dashboard base reportado por el usuario; los módulos administrativos siguen sin validación manual en el AMD.
