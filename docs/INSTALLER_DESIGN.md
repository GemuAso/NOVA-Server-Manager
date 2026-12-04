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
