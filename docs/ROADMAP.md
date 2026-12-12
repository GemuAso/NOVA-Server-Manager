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
- [x] Ejecutar la prueba de concepto OpenSSL 3.5.10 desde fuente oficial en CI x86_64 (2026-12-12): PASS en GitHub Actions, commit `e2c49b8b60bfec2175e253d077cf311eff731e7f`. SHA-256 de fuente y firma PGP upstream válidos; build generado en la ruta esperada; pruebas Ed25519 positiva/negativas, vector SHA-256 y linkage PASS; artefacto CI cargado. Alcance exclusivo del runner Ubuntu 24.04 x86_64; no valida ARM64, bootstrap completo ni instalación NOVA. El bloqueo del 2026-12-04 se conserva como antecedente histórico y fue resuelto por la corrección de ruta.
- [x] Repetir el build y las pruebas de forma nativa en ARM64/aarch64 (2026-12-12): PASS en run #20; evidencia y alcance registrados abajo. No inferir compatibilidad con otras distribuciones/ABI.
- [x] Implementar y ejecutar prueba de concepto de firma Ed25519 y verificación SHA-256, incluyendo casos negativos, en CI nativo x86_64 y ARM64 (2026-12-12): PASS; no equivale a integrar el verificador en el bootstrap.
- [ ] Definir manifiesto firmado, hashes y política de fijación de artefactos para releases. Diseño aprobado: Ed25519 + SHA-256; clave pública anclada en bootstrap confiable.
- [x] Aprobar OpenSSL incluido en el bootstrap como verificador temporal del instalador (2026-12-04): no se instala en el host ni será dependencia de ejecución de NOVA. POC compilada y probada nativamente en x86_64 y ARM64 (2026-12-12); sigue pendiente resolver portabilidad de libc e integración.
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
- [x] CI smoke test en Ubuntu 24.04 x86_64 (run #3, commit `57a0d8bb3896aa0794297dfafe9ce78c561db65f`): PASS; seis tests unitarios, compileall, dependencias verificadas y sintaxis del launcher. https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/48999414354.
- [ ] Ejecutar y validar el dashboard y collectors en el AMD Linux Mint 22.3 (prueba manual autorizada, todavía no ejecutada).
- [ ] Confirmar permisos reales de lectura de Docker como usuario normal.
- [ ] Mejorar métricas de CPU y telemetría periódica.
- [ ] SQLite y migraciones.
- [ ] Alta segura del administrador inicial antes de cualquier acceso remoto.
- [ ] Autenticación/autorización y configuración segura de acceso LAN.
- [ ] Puerto configurable (8765 por defecto en producción; 8766 reservado para desarrollo).

## Módulos posteriores
- [ ] Registro y descubrimiento Docker / Compose / systemd.
- [ ] Adaptadores NetworkManager / Netplan / systemd-networkd.
- [ ] Gestión Wi-Fi y Ethernet con rollback.
- [ ] Tailscale y firewall.
- [ ] Logs, respaldos, actualizaciones y rollback.


### Prueba de concepto OpenSSL 3.5.10 — CI x86_64 (2026-12-12)
- Workflow: `.github/workflows/openssl-verifier-poc.yml`, ejecución [48996101682](https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/48996101682), job `Build and test OpenSSL 3.5.10 (x86_64)`.
- Commit probado: `e2c49b8b60bfec2175e253d077cf311eff731e7f` (PR #2, rama `fix/openssl-verifier-output-path`).
- Entorno: GitHub-hosted runner Ubuntu 24.04.5 LTS, x86_64; `BUILD_JOBS=2`.
- Fuente: SHA-256 fijado `809c73022dfbda5dc7c6c6908cb838d59cbbace61c02f4e6b5cbf0b3c456ca03` verificado; GPG reportó `Good signature` y fingerprint primario `B146647E45A7B33947AB226B2A2C87D161692D40`.
- Corrección: `OUTPUT_DIR` se crea y resuelve a ruta absoluta antes del `cd` al árbol temporal; el ejecutable se generó en `dist/openssl/linux-x86_64/openssl`.
- Resultado: PASS. OpenSSL 3.5.10; firma Ed25519 válida aceptada; manifiesto alterado y clave no autorizada rechazados; vector SHA-256 de `abc` correcto; `ldd` mostró solo `libc.so.6` y el cargador, sin `libcrypto`/`libssl` dinámicas ni bibliotecas ausentes; artefacto de tres archivos cargado correctamente.
- Artefacto: `nova-openssl-verifier-3.5.10-linux-x86_64`, ID `16625594959`, tamaño 3,297,607 bytes, retención de 14 días. ZIP SHA-256 `32e13db61c91e190a121dd448176efac6096cf6c57b4dce27469f8542d419b0d`.
- Seguridad/alcance: la compilación y pruebas ocurrieron en CI; no se ejecutaron comandos ni se instalaron dependencias en equipos del usuario. El `apt-get` del workflow instala herramientas de compilación únicamente en el runner efímero, no en el host final.
- Limitaciones: la prueba acredita el candidato x86_64 en ese runner, no un binario estático universal ni compatibilidad con Mint/Ubuntu en todos los hosts; `libc` y el cargador siguen siendo dependencias del sistema. ARM64/aarch64, autenticidad inicial del bootstrap, integración del verificador, formato final del manifiesto, extracción segura y paquete NOVA completo siguen pendientes.
- Siguiente paso: adaptar el build/CI para un objetivo ARM64 nativo y ejecutar el mismo conjunto de pruebas. No integrar aún el verificador al instalador.

## Validación OpenSSL nativa x86_64 + ARM64 — 2026-12-12

- [x] Ejecutar build y pruebas del verificador OpenSSL 3.5.10 en runners nativos de GitHub Actions para ambas arquitecturas (run #20, commit `79433a6e84ab5b2e7027be8d79fc11dd65db6882`): **PASS**.
- x86_64: build en `ubuntu-24.04`; pruebas Ed25519 positiva y negativas, vector SHA-256 `abc`, versión y enlaces dinámicos; artefacto ID `16625892379`, 3,297,606 bytes, ZIP SHA-256 `c8169ba8aaed9e72679ebb140f74b8ef8cefbe8e5dbb171e75dd42ba640478d2`.
- ARM64/aarch64: build en `ubuntu-24.04-arm`; mismo conjunto de pruebas; artefacto ID `16626391746`, 3,625,560 bytes, ZIP SHA-256 `f5565e8224c7716f04c5bdb5df8d4bb0299f46e1e6127a5439ebe9d0370e1373`.
- Ambos binarios verificaron firma Ed25519 válida, rechazaron casos negativos, calcularon SHA-256 correctamente y no mostraron dependencias dinámicas `libcrypto`/`libssl`. `ldd` mostró dependencia de `libc.so.6` y del cargador nativo de cada arquitectura.
- Los artefactos de CI tienen retención de 14 días (expiran el 2026-12-26). Son artefactos de prueba, no releases ni paquetes de instalación.
- Ejecución verificable: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/48996567441
- Límite: esto valida la compilación y pruebas en los dos runners nativos, no compatibilidad universal con cualquier distribución/versión de glibc ni instalación final. No prueba autenticidad inicial del bootstrap, extracción segura, integración con `install.sh`, ni el paquete NOVA completo. No se ejecutó nada en equipos del usuario.
- Siguiente: revisión de seguridad del código, cadena de confianza y formato de manifiesto antes de integrar el verificador. Después, pruebas aisladas en VM limpia para los sistemas objetivo. No integrar todavía en el instalador.


### Verificación de política HTTPS en CI — ejecución #26 (2026-12-12)

- Commit: `fcad5d03e70c0748e5d6d45c201a77851873ea74`, rama `fix/openssl-verifier-output-path`, PR #2.
- Ejecución: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/48997686628.
- Resultado global: **PASS**. Los jobs nativos `x86_64` (runner `ubuntu-24.04`) y `aarch64` (runner `ubuntu-24.04-arm`) completaron correctamente build, pruebas criptográficas/linkage y carga de artefactos.
- Se añadió una comprobación explícita en CI que exige que las tres descargas del script de build declaren `--proto '=https' --proto-redir '=https' --tlsv1.2`. La comprobación pasó en ambas arquitecturas.
- Esto valida la política HTTPS declarada en el script y el POC del verificador en esos runners; no valida el bootstrap completo, la raíz de confianza inicial, el formato final del manifiesto, extracción segura, compatibilidad universal de libc ni la instalación NOVA.
- No se ejecutó ni instaló nada en equipos del usuario. APT continúa limitado a herramientas de compilación en runners efímeros.
