# Diseño anterior de bootstrap y formato de paquete — supersedido

> **Estado:** diseño archivado el 2026-12-04 por decisión de adoptar paquetes Debian (.deb) y un repositorio APT firmado. Se conserva para trazabilidad; no es la especificación vigente.

## Decisión vigente

La unidad de distribución es un paquete Debian .deb. El canal online será un repositorio APT estático alojado en GitHub Pages; el canal offline utilizará el mismo paquete firmado junto con un conjunto completo de dependencias Debian para la distribución/base y arquitectura objetivo.

Cadena de confianza APT:
1. El administrador provisiona una clave pública OpenPGP de NOVA por un canal confiable y valida su huella.
2. Configura una fuente APT con un keyring exclusivo y Signed-By.
3. APT valida InRelease (o Release.gpg + Release).
4. Los metadatos autenticados contienen hashes de los índices Packages.
5. Los índices autenticados contienen hashes de los .deb.
6. APT verifica los paquetes antes de instalarlos. No se permite trusted=yes.

GitHub Pages aloja archivos estáticos; la generación de índices y la firma ocurren antes de publicar.

## Canal offline

El medio offline contiene el .deb de NOVA, todos los .deb requeridos por las dependencias del sistema, inventario de versiones/arquitecturas y hashes. La instalación debe verificar la confianza con una clave pública provisionada previamente. La clave no puede aceptarse únicamente porque venga dentro del medio que se verifica. Un SHA-256 almacenado junto al archivo no sustituye una firma.

Runtime privado CPython 3.12.16 y dependencias Python se incluirán dentro del paquete NOVA. Dependencias del sistema se declararán en metadatos Debian y se incluirán en el bundle cuando no estén garantizadas en el host.

## Firma y custodia

- Clave OpenPGP dedicada al repositorio APT.
- Clave privada fuera de Git, hosts NOVA y artefactos públicos.
- Firma aislada/controlada; preferir proceso offline, HSM o servicio firmante restringido.
- Definir huella, expiración, rotación, revocación, recuperación y migración de keyring antes del primer release.
- Definir caducidad de metadatos y protección frente a replay/downgrade.

## Pruebas exigidas

- Rechazo de InRelease ausente, inválido, expirado o alterado.
- Rechazo de índice Packages cuyo hash no coincida con Release.
- Rechazo de .deb cuyo hash no coincida con Packages.
- Instalación APT con Signed-By; rechazo de repositorio sin firma y clave equivocada.
- Instalación local sin WAN con bundle completo y clave ya confiada.
- Actualización, eliminación y purge, preservando datos según política.
- Pruebas independientes para amd64/arm64, Ubuntu Server 24.04 y Linux Mint 22.x.

## Historial que no debe reinterpretarse

La propuesta anterior usaba un tarball autónomo, manifiesto detached Ed25519 y bootstrap con OpenSSL. La prueba de concepto OpenSSL 3.5.10 x86_64 quedó **BLOCKED**: el entorno aislado no resolvió github.com y no se observó ejecución CI. La sintaxis Bash en copias temporales fue PASS únicamente para ese alcance limitado. No se construyó ni validó un verificador portable.

La decisión anterior OpenSSL/Ed25519 queda **supersedida** para la distribución del producto. No borrar scripts ni resultados históricos en esta transición; su limpieza o archivo en el árbol de código se decidirá tras inspeccionar dependencias y CI.

## Estado de implementación

No existe .deb de NOVA, repositorio APT, firma OpenPGP, configuración GitHub Pages, bundle offline ni pruebas de instalación/actualización/eliminación APT.
