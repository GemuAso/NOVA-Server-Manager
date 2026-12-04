# Diseño del instalador

1. El modelo de hardware, CPU, RAM y discos no son requisitos de instalación.
2. Detectar distribución, versión, arquitectura, init y capacidades opcionales. NOVA no debe exigir que el administrador tenga Python o pip instalados: el paquete/instalador debe proporcionar un runtime privado compatible de Python (mínimo 3.11) y sus dependencias. El Python del sistema no se modifica ni se sustituye.
3. No requerir escritorio.
4. Docker, Tailscale, NetworkManager, Netplan y nftables son integraciones opcionales.
5. La etapa inicial es de solo lectura.
6. Las operaciones privilegiadas futuras serán explícitas, auditables e idempotentes.
7. La instalación base no sobrescribirá configuraciones de red, Docker ni servicios existentes.
8. El mismo install.sh servirá desde un clon Git y desde un archivo de lanzamiento.
9. El instalador final debe resolver automáticamente los requisitos de NOVA. El runtime privado de Python y las dependencias de aplicación deben estar incluidos en el paquete o adquirirse automáticamente desde artefactos oficiales verificados; nunca se debe pedir al usuario que instale Python, pip, FastAPI o Uvicorn manualmente.
10. Deben existir modalidades online y offline con el mismo resultado funcional. La modalidad offline debe incluir todos los artefactos de NOVA necesarios para la plataforma objetivo, incluidas dependencias Python y runtime; la modalidad online puede descargar esos mismos artefactos. Los artefactos se deben fijar por versión, plataforma y arquitectura, y verificar criptográficamente antes de instalarlos.
11. Objetivos iniciales: Ubuntu Server 24.04 LTS y Linux Mint 22.x.
12. NOVA se ejecutará mediante systemd y no será dependencia de los servicios administrados.
13. La gestión de red distinguirá Wi-Fi y Ethernet, con perfiles y recuperación ante pérdida de conectividad.

14. El diagnóstico preliminar informa si detecta paquetes/metapaquetes de escritorio y si la sesión actual es gráfica; esta detección es informativa y nunca debe convertirse en requisito de instalación.
15. La detección de plataforma debe usar condicionales explícitos compatibles con `set -e`, sin terminar anticipadamente cuando una versión no coincide.

16. La clasificación desktop/headless debe ser conservadora: ausencia de un metapaquete no demuestra que no haya escritorio. Combinar paquetes de sesión y archivos de sesión X11/Wayland; si no hay evidencia suficiente, informar "unknown" en vez de afirmar "no".
17. Cada prueba del instalador debe seguir docs/DOCUMENTATION_STANDARDS.md y distinguir PASS, FAIL, INCONCLUSIVE y BLOCKED.

18. Runtime mínimo aprobado el 2026-12-04: Python 3.11 o superior. Decisión revisada y aprobada el 2026-12-04: NOVA distribuirá y administrará un runtime privado compatible. El preflight debe comprobar la plataforma y arquitectura para seleccionar el artefacto correcto; no debe bloquear por ausencia de Python del sistema ni modificar su instalación.
19. En la prueba de Mint 22.3 del 2026-12-04, `python3 -m venv` creó un entorno funcional con Python 3.12.3 y pip 24.0; `sys.prefix` distinto de `sys.base_prefix` confirmó el aislamiento. Este resultado demuestra capacidad del entorno de prueba, no define por sí solo la matriz final de runtime ni valida la instalación.

20. El manifiesto directo inicial fija FastAPI 0.165.1 y Uvicorn 0.55.0 para Python >=3.11. `requirements-lock.txt` fija las 14 dependencias y registra SHA-256 de los wheels obtenidos para CPython 3.12 ABI (cp312) en Linux x86_64. Es un lock de artefactos para ese conjunto concreto, no un lock multiplataforma; la validación estricta de hashes se documenta en el punto 38.
21. Prueba de dependencias del 2026-12-04: instalación temporal desde `requirements.txt` completada, `pip check` sin dependencias rotas e importación de ambas librerías exitosa. No se validaron Python 3.11, ARM64 ni instalación offline.
22. Decisión aprobada el 2026-12-04: experiencia de instalación autónoma. El usuario ejecuta el instalador y NOVA resuelve automáticamente runtime, dependencias, usuario de servicio, directorios y unidad systemd. No se exige Python, pip, Git ni herramientas de desarrollo en el host final. Python se mantiene privado bajo el árbol de NOVA; nunca se reemplaza el Python del sistema.
23. Distribución: preparar artefactos versionados por sistema operativo/base compatible y arquitectura (x86_64 y ARM64). Online descarga los artefactos oficiales y verifica integridad; offline incluye runtime y dependencias necesarias. Ambas modalidades deben converger en la misma instalación. La integración con systemd y las bibliotecas base del SO siguen siendo requisitos del sistema operativo, no dependencias Python empaquetables.
24. Decisión aprobada el 2026-12-04: el canal de distribución será GitHub Releases. No se mantendrá un repositorio APT/DEB, PyPI, índice de paquetes ni biblioteca externa de NOVA para la instalación del producto.
25. El artefacto de instalación será un paquete autónomo `.tar.gz` por plataforma/base compatible y arquitectura. El mismo archivo se podrá descargar desde GitHub Releases o proporcionar localmente al instalador; ambos caminos deben converger en el mismo proceso y resultado.
26. El paquete contendrá el instalador, la aplicación, runtime privado CPython, dependencias Python, manifiesto de versiones/hashes y avisos de licencias. No dependerá de Git, pip, uv, APT ni PyPI en el host final.
27. El runtime y la aplicación se instalarán bajo el árbol privado de NOVA (por ejemplo, `/opt/nova`); no se instalarán módulos Python en `/usr/lib/python*`, `/usr/local/lib/python*` ni en el site-packages global del sistema. La configuración, datos y logs conservarán sus rutas separadas bajo `/etc/nova`, `/var/lib/nova` y `/var/log/nova`.
28. El modo online utilizará un punto de entrada alojado en GitHub para obtener la versión estable/pinned del paquete de GitHub Releases. El modo local aceptará la ruta a un paquete previamente descargado. No se debe resolver una versión flotante ni descargar dependencias Python desde índices públicos durante la instalación.
29. Formato exterior aprobado para el primer prototipo: `.tar.gz`, por máxima disponibilidad de herramientas de extracción en Linux. No usar `.tar.zst` como requisito del instalador, pues exigiría disponibilidad de zstd. El runtime de Python Build Standalone también se distribuye como `.tar.gz` en la variante install_only_stripped.
30. Cada paquete debe identificar producto/versión, distribución/base, arquitectura y versión de runtime. Debe verificarse mediante SHA-256 y un manifiesto firmado cuya clave pública de confianza esté anclada en el instalador. Un checksum descargado junto al paquete, sin autenticación, no es suficiente.
31. Los activos de GitHub Releases deben mantenerse por debajo del límite de 2 GiB por archivo. La cantidad y el tamaño del paquete deben revisarse en cada release; no se utilizará GitHub como repositorio de paquetes de sistema.
32. Referencia inicial para el prototipo, no todavía fijación de producción: CPython 3.12.16 de Python Build Standalone, release 20261201, variantes `x86_64-unknown-linux-gnu` y `aarch64-unknown-linux-gnu`, `install_only_stripped`. SHA-256 se debe verificar contra el activo exacto antes de descargar/usar. La versión final se fija al construir el paquete NOVA.
33. La distribución de Python Build Standalone puede tener dependencias de bibliotecas base del sistema. El instalador debe comprobarlas y reportar claramente cualquier requisito faltante; no prometer independencia absoluta del sistema operativo.
34. La distribución se considera decisión aprobada, no implementación. Todavía no existe un paquete NOVA Release ni un flujo de instalación online/local implementado.

35. Prueba del runtime privado y dependencias — 2026-12-04: ejecutada por el usuario en Linux Mint 22.3 x86_64 con CPython 3.12.16 de Python Build Standalone (release 20261201, `install_only_stripped`). El artefacto se descargó y su SHA-256 coincidió; se extrajo y reubicó bajo un directorio temporal; se creó un entorno virtual desde ese intérprete; se instalaron las dependencias fijadas en `requirements.txt`/`requirements-lock.txt`; `pip check` informó `No broken requirements found`; se importaron FastAPI 0.165.1, Uvicorn 0.55.0, Pydantic 2.14.4 y Pydantic Core 2.50.5; `ldd` de la extensión nativa de Pydantic Core no mostró bibliotecas faltantes. Resultado: PASS para runtime privado + dependencias en Mint 22.3 x86_64. El `trap` eliminó el directorio temporal. Limitaciones: la salida reportada contiene caché de pip, por lo que esta prueba no demuestra instalación offline; no prueba el paquete NOVA, hashes de wheels, ARM64, Python 3.11 ni Ubuntu Server 24.04. No se instaló NOVA ni se modificó el sistema.

36. Prueba de instalación desde wheelhouse local — 2026-12-04: ejecutada por el usuario en Linux Mint 22.3 x86_64 con CPython privado 3.12.16 (Python Build Standalone, release 20261201). Se descargó y verificó el runtime por SHA-256; se creó un entorno temporal de construcción y se obtuvieron los 14 wheels de las dependencias fijadas. En un segundo entorno virtual independiente, la instalación se ejecutó con `PIP_NO_INDEX=1`, `--no-index` y `--find-links` apuntando exclusivamente al wheelhouse local. FastAPI 0.165.1, Uvicorn 0.55.0, Pydantic 2.14.4 y Pydantic Core 2.50.5 se importaron correctamente; `pip check` no encontró dependencias rotas. Resultado: PASS para instalación desde artefactos locales sin consultar índices. La descarga inicial de runtime/wheels sí tuvo conexión disponible y pip informó uso de caché; no se probó aislamiento físico de red. El `trap` eliminó los temporales; no se instaló NOVA ni se modificó el sistema. Pendiente: fijar hashes de wheels en un lock/manifiesto verificable y repetir la instalación con validación obligatoria de hashes.

37. El 2026-12-04 se incorporaron al `requirements-lock.txt` los SHA-256 de los 14 wheels del wheelhouse x86_64/cp312 generado en la prueba del usuario. Los hashes identifican los artefactos exactos observados, pero aún no se ha ejecutado la instalación con `--require-hashes`; la prueba positiva y la prueba negativa con un wheel modificado siguen pendientes. No usar este lock como cobertura de Python 3.11 ni ARM64 hasta añadir los hashes de sus wheels compatibles.

38. **Validación estricta del lock con hashes — 2026-12-04: PASS**. Entorno: Linux Mint 22.3 x86_64, CPython privado 3.12.16 de Python Build Standalone (release 20261201). El usuario ejecutó una prueba temporal que verificó el SHA-256 del runtime; descargó exactamente 14 wheels mediante `pip download --require-hashes --only-binary=:all:`; creó un segundo entorno virtual e instaló el conjunto exclusivamente desde wheelhouse con `PIP_CONFIG_FILE=/dev/null`, `PIP_NO_INDEX=1`, `--no-index`, `--find-links` y `--require-hashes`; `pip check` informó `No broken requirements found`; FastAPI 0.165.1, Uvicorn 0.55.0, Pydantic 2.14.4 y Pydantic Core 2.50.5 se importaron correctamente. Prueba negativa: se modificó una copia de un wheel manteniendo un ZIP válido; pip la rechazó por discrepancia de hash. Resultado: PASS para verificación de hashes, instalación local estricta y detección de artefacto alterado en el objetivo cp312/x86_64. La descarga inicial se hizo con conexión disponible y pip informó uso de caché; no se demuestra aislamiento físico de red ni instalación completa de NOVA. Los temporales se eliminaron con `trap`; no se usó sudo ni se modificó el sistema. Python 3.11, ARM64/aarch64, Ubuntu Server 24.04 y el paquete autónomo completo siguen pendientes.


39. Decisión confirmada el 2026-12-04: primer paquete NOVA utilizará CPython 3.12.16 de Python Build Standalone. La autenticidad del paquete requerirá firma digital obligatoria y SHA-256. El algoritmo de firma propuesto para el formato de manifiesto es Ed25519; la clave pública de confianza deberá estar anclada en el punto de entrada confiable del instalador, no aceptarse únicamente desde el propio paquete.
40. Cambio del preflight — 2026-12-04: se elimina la detección/ejecución del Python del host y el bloqueo asociado. El diagnóstico solo informa que Python del host no es requerido ni evaluado. La verificación del runtime privado CPython 3.12.16 pertenece al flujo de instalación del paquete, que aún no está implementado. Prueba parcial ejecutada el 2026-12-04: `bash -n` PASS y ejecución con `PATH` sin Python PASS para la independencia del intérprete del host; el resultado global fue BLOCKED por ausencia de systemd en el contenedor Debian 13 de prueba. Sigue pendiente repetir en Linux Mint 22.3 con systemd activo.


41. **Verificación criptográfica inicial — decisión aprobada el 2026-12-04:** el instalador utilizará OpenSSL, suministrado dentro del bootstrap confiable, para verificar la firma Ed25519 del manifiesto y después comprobar el SHA-256 del paquete antes de extraer, instalar o ejecutar componentes incluidos. La clave pública de confianza debe estar anclada en un punto de entrada del instalador que sea independiente del paquete que se verifica. El bootstrap debe ejecutar su copia temporal de OpenSSL sin instalarla en el sistema ni modificar paquetes del host. Si el verificador incluido no es compatible o la verificación falla, el instalador debe fallar de forma segura y no continuar.
42. OpenSSL incluido en el bootstrap es únicamente una herramienta de verificación previa a la instalación; se ejecuta desde el propio paquete de instalación y no se instala globalmente. **No será una dependencia de ejecución de NOVA**. La aplicación, su runtime CPython y las dependencias Python deben quedar dentro del paquete privado. Tras la instalación, NOVA no debe invocar ni requerir OpenSSL para iniciar, operar, administrar servicios o ejecutar sus tareas habituales. No se solicitará al usuario instalar paquetes adicionales mediante APT ni otros gestores para satisfacer dependencias propias de NOVA.
43. La versión y capacidad criptográfica de la copia de OpenSSL incluida deben comprobarse automáticamente antes de la verificación. El usuario no debe instalar OpenSSL ni ninguna otra dependencia adicional en el host. Debe evaluarse una distribución estática/portable para las arquitecturas objetivo; hasta superar pruebas de portabilidad y compatibilidad, esta solución sigue pendiente.
44. La firma, el manifiesto, el anclaje y la verificación todavía no están implementados ni probados. La aprobación de esta arquitectura no equivale a validar la cadena de confianza, el comando de verificación, la rotación de claves o la instalación de un paquete firmado.


45. El diseño detallado del bootstrap, la cadena de confianza, el manifiesto, la firma detached, la verificación SHA-256 y la extracción segura se mantiene en [BOOTSTRAP_AND_PACKAGE_FORMAT.md](BOOTSTRAP_AND_PACKAGE_FORMAT.md). Ese documento es especificación en desarrollo; no representa código implementado.
46. OpenSSL no se instalará en el host: el bootstrap llevará una copia temporal del verificador. La compilación portable/estática y su funcionamiento en x86_64/ARM64 deben probarse antes de elegir versión/build. El servicio NOVA instalado no debe depender del bootstrap ni de OpenSSL.
47. Puerta de pruebas: antes de una prueba significativa deben definirse hipótesis, criterio de aceptación, alcance, plataforma, procedimiento y riesgos. PASS se registra y permite continuar según prerrequisitos. FAIL, INCONCLUSIVE o BLOCKED obliga a detener la línea afectada, registrar el resultado y consultar al usuario antes de ejecutar diagnóstico adicional o cambios dependientes.


## Decisión de distribución Debian/APT — 2026-12-04

Esta decisión sustituye los puntos históricos 24–30 de la primera propuesta .tar.gz. Los registros de pruebas Python anteriores se conservan con su alcance exacto.

1. Unidad de instalación: nova-server-manager_<version>_<architecture>.deb.
2. Canal online: repositorio APT estático firmado, inicialmente alojado en GitHub Pages del repositorio actual.
3. Canal offline: el mismo .deb firmado, acompañado por todos los .deb de dependencias del sistema no garantizadas en el host, un inventario y hashes. La primera confianza debe provisionarse previamente.
4. Dentro del .deb: aplicación, runtime privado CPython 3.12.16, dependencias Python, unidad systemd, metadatos y licencias. No exigir Python, pip, Git ni índices Python.
5. Dependencias del sistema: declarar mediante campos Debian Depends/relaciones adecuadas. Para offline, resolver recursivamente dependencias según distribución/base y arquitectura objetivo.
6. El paquete debe permitir instalación, actualización, eliminación y purge con semántica Debian. La eliminación normal preservará configuración y datos.
7. Repositorio: estructura estándar APT con pool/, dists/stable/main/binary-amd64, binary-arm64, Packages, Release e InRelease.
8. Firma: clave OpenPGP dedicada, mantenida fuera de GitHub Actions ordinario y fuera de hosts NOVA. Clientes usarán Signed-By; prohibido trusted=yes y evitar apt-key.
9. GitHub Pages no genera ni firma repositorios: CI debe generar índices, hashes y metadatos; el proceso de firma firma Release antes de publicar InRelease.
10. Los artefactos publicados son inmutables por versión.
11. No afirmar que el canal offline es completo hasta probar en una VM limpia sin WAN que el bundle resuelve dependencias e instala el servicio. Probar también actualización y eliminación offline.
12. Plataformas y arquitecturas solo se declaran soportadas tras PASS independiente. El lock Python cp312/x86_64 actual no cubre arm64 ni Python 3.11.
13. No se autoriza aún instalar paquetes en el servidor AMD ni modificar su configuración APT, GitHub Pages o secretos de firma. Primero diseñar, revisar y probar pipeline en CI.


## Prueba inicial sobre servidor funcional

La estrategia de primera prueba se define en `LIVE_SERVER_TEST_PLAN.md`. El único entorno disponible inicialmente es el servidor físico Linux Mint 22.3 x86_64, por lo que se hará una prueba en caliente cuidadosamente segmentada. La aprobación del plan no autoriza ejecución en el host.

- Construir el paquete fuera del servidor.
- Separar diagnóstico de solo lectura, simulación APT, instalación, arranque y desinstalación como fases con autorizaciones explícitas.
- La instalación no debe actualizar paquetes generales ni modificar servicios ajenos.
- La primera prueba de servicio será local (127.0.0.1); el acceso LAN/Tailscale se deja para una fase posterior de seguridad y red.
- Prohibido reiniciar el host, Docker, Jellyfin, GameAP, Tailscale, SSH o alterar red/firewall.
- En caso de FAIL, INCONCLUSIVE o BLOCKED, detener la línea y pedir decisión al usuario según `DOCUMENTATION_STANDARDS.md`.
