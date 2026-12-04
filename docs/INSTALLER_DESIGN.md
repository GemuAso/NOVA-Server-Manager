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

20. El manifiesto directo inicial fija FastAPI 0.165.1 y Uvicorn 0.55.0 para Python >=3.11. El archivo `requirements-lock.txt` registra versiones transitivas observadas en Mint 22.3 x86_64 con Python 3.12.3; hasta incorporar hashes y validar otras plataformas, es un lock de versiones, no un lock de integridad completo.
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
