# Diseño del instalador

1. El modelo de hardware, CPU, RAM y discos no son requisitos de instalación.
2. Detectar distribución, versión, arquitectura, init, Python y capacidades opcionales.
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

17. En la prueba de Mint 22.3 del 2026-12-04, `python3 -m venv` creó un entorno funcional con Python 3.12.3 y pip 24.0; `sys.prefix` distinto de `sys.base_prefix` confirmó el aislamiento. Este resultado demuestra capacidad del entorno de prueba, no define por sí solo la matriz final de runtime ni valida la instalación.
