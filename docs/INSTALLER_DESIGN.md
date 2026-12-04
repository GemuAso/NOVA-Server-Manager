# Diseño del instalador

1. El modelo de hardware, CPU, RAM y discos no son requisitos de instalación.
2. Detectar distribución, versión, arquitectura, init, Python >=3.11 y capacidades opcionales. La instalación debe detenerse sin cambios si no hay un intérprete compatible.
3. No requerir escritorio.
4. Docker, Tailscale, NetworkManager, Netplan y nftables son integraciones opcionales.
5. La etapa inicial es de solo lectura.
6. Las operaciones privilegiadas futuras serán explícitas, auditables e idempotentes.
7. La instalación base no sobrescribirá configuraciones de red, Docker ni servicios existentes.
8. El mismo install.sh servirá desde un clon Git y desde un archivo de lanzamiento.
9. La instalación offline requerirá dependencias empaquetadas por distribución y arquitectura.
10. Objetivos iniciales: Ubuntu Server 24.04 LTS y Linux Mint 22.x.
11. NOVA se ejecutará mediante systemd y no será dependencia de los servicios administrados.
12. La gestión de red distinguirá Wi-Fi y Ethernet, con perfiles y recuperación ante pérdida de conectividad.

13. El diagnóstico preliminar informa si detecta paquetes/metapaquetes de escritorio y si la sesión actual es gráfica; esta detección es informativa y nunca debe convertirse en requisito de instalación.
14. La detección de plataforma debe usar condicionales explícitos compatibles con `set -e`, sin terminar anticipadamente cuando una versión no coincide.

15. La clasificación desktop/headless debe ser conservadora: ausencia de un metapaquete no demuestra que no haya escritorio. Combinar paquetes de sesión y archivos de sesión X11/Wayland; si no hay evidencia suficiente, informar "unknown" en vez de afirmar "no".
16. Cada prueba del instalador debe seguir docs/DOCUMENTATION_STANDARDS.md y distinguir PASS, FAIL, INCONCLUSIVE y BLOCKED.

17. Runtime mínimo aprobado el 2026-12-04: Python 3.11 o superior. El preflight debe localizar un intérprete compatible; si solo encuentra versiones inferiores o no encuentra Python, debe bloquear y no modificar el host. La estrategia para proporcionar el runtime se define en la etapa 1.
18. En la prueba de Mint 22.3 del 2026-12-04, `python3 -m venv` creó un entorno funcional con Python 3.12.3 y pip 24.0; `sys.prefix` distinto de `sys.base_prefix` confirmó el aislamiento. Este resultado demuestra capacidad del entorno de prueba, no define por sí solo la matriz final de runtime ni valida la instalación.

19. El manifiesto directo inicial fija FastAPI 0.165.1 y Uvicorn 0.55.0 para Python >=3.11. El archivo `requirements-lock.txt` registra versiones transitivas observadas en Mint 22.3 x86_64 con Python 3.12.3; hasta incorporar hashes y validar otras plataformas, es un lock de versiones, no un lock de integridad completo.
20. Prueba de dependencias del 2026-12-04: instalación temporal desde `requirements.txt` completada, `pip check` sin dependencias rotas e importación de ambas librerías exitosa. No se validaron Python 3.11, ARM64 ni instalación offline.
