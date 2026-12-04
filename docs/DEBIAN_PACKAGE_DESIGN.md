# Diseño del paquete Debian de NOVA

## Unidad y nombres
- Paquete binario: nova-server-manager.
- Archivo: nova-server-manager_<version>_<architecture>.deb.
- Arquitecturas Debian: amd64 y arm64.
- No reutilizar una versión para binarios distintos. Cada arquitectura tendrá un paquete independiente.

## Contenido
El .deb incluirá aplicación NOVA, runtime privado CPython 3.12.16 validado para la plataforma/arquitectura, dependencias Python fijadas, unidad systemd, metadatos y licencias. No requiere Python, pip ni Git en el host.

Rutas:
- Aplicación/runtime: /opt/nova
- Configuración: /etc/nova
- Datos: /var/lib/nova
- Logs: /var/log/nova
- Unidad systemd: ruta estándar elegida por el empaquetador Debian.

## Dependencias Debian
- Bibliotecas compartidas externas del runtime y módulos nativos deben detectarse y declararse en Depends.
- No asumir que Ubuntu y Mint tienen idénticas versiones de bibliotecas.
- No incluir herramientas de build como dependencias de ejecución.
- Runtime privado no significa independencia de glibc/libstdc++ y otras bibliotecas base: validar ABI mínima y declarar dependencias.
- Inspeccionar ELF con herramientas como readelf/dpkg-shlibdeps y contrastar en VMs limpias.
- No depender de python3, python3-pip ni paquetes Python globales para ejecutar NOVA.

## Ciclo de vida Debian
- postinst: crear usuario/grupo de sistema si procede, preparar permisos, recargar systemd y habilitar/iniciar según política aprobada.
- prerm: detener/deshabilitar la unidad NOVA de forma segura al eliminar.
- postrm: preservar configuración y datos en remove; purgar solo con semántica purge.
- Scripts idempotentes, mínimos y auditables.
- No ejecutar operaciones de red, firewall, Docker ni cambios sobre servicios administrados desde scripts de paquete.
- No reiniciar servicios ajenos.
- Definir política de reinicio de NOVA durante upgrade.

## Canal offline
El bundle se genera por distribución/base y arquitectura, y contiene el .deb NOVA, la clausura completa de dependencias Debian, inventario y hashes. Antes de instalar:
1. Comprobar ID, versión/codename y arquitectura del host.
2. Verificar firma/autenticidad con clave pública NOVA provisionada previamente.
3. Verificar hashes e inventario de cada .deb.
4. Confirmar que todas las dependencias están presentes y no habrá descargas.
5. Instalar desde un repositorio local o fuente local APT.
6. Verificar paquete y servicio sin depender de WAN.

No afirmar que dpkg -i resuelve dependencias. El bundle debe preparar la clausura completa y utilizar APT contra una fuente local cuando sea posible.

## Pruebas de aceptación
- dpkg-deb --info, --contents y lintian.
- Instalación y upgrade APT en VM limpia conectada.
- Instalación desde fuente local en VM sin WAN.
- Actualización offline a una versión posterior.
- Remove y purge con verificación de preservación esperada.
- Fallo seguro ante arquitectura/base incorrecta, dependencia faltante, hash incorrecto o firma inválida.
- Confirmar que Python del sistema no se instala ni modifica.
- Permisos, usuario de servicio, systemd y rutas.
- Pruebas independientes Ubuntu Server 24.04 y Mint 22.x; amd64 y arm64.

## Estado
Diseño aprobado; construcción, scripts, dependencias y pruebas todavía no implementados.
