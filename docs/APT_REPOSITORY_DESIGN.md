# Diseño del repositorio APT de NOVA

## Objetivo
Ofrecer instalación y actualización mediante APT y conservar un canal offline completo. El repositorio será estático y se alojará inicialmente en GitHub Pages del repositorio existente GemuAso/NOVA-Server-Manager. No se requiere un segundo repositorio en esta etapa.

## Estructura
Estructura Debian estándar, con distribución inicial stable y componente main:

```
dists/stable/
  InRelease
  Release
  Release.gpg
  main/binary-amd64/Packages[.gz]
  main/binary-arm64/Packages[.gz]
pool/main/n/nova-server-manager/*.deb
```

## Cadena de confianza
1. El administrador provisiona la clave pública OpenPGP de NOVA por un canal confiable y valida su huella.
2. Configura la fuente APT usando Signed-By con un keyring exclusivo de NOVA.
3. APT valida InRelease (o Release.gpg + Release).
4. Release autentica los índices Packages mediante hashes.
5. Packages autentica los archivos .deb mediante hashes.
6. APT verifica la cadena antes de instalar.

Prohibido usar apt-key, trusted=yes, allow-insecure o aceptar una clave descargada sin verificación independiente. La clave pública debe tener huella documentada y procedimiento de rotación/revocación.

## Generación y publicación
- Construir paquetes .deb por versión y arquitectura.
- Generar Packages y su compresión; generar Release con SHA-256, fecha y Valid-Until.
- Firmar Release con una clave OpenPGP dedicada y producir InRelease y Release.gpg.
- Publicar el repositorio completo de forma atómica mediante GitHub Pages.
- Mantener artefactos versionados inmutables; no reemplazar un paquete publicado con el mismo número de versión.
- Validar desde un cliente limpio que APT verifica firmas, índices y paquetes.

GitHub Pages solo aloja archivos estáticos: CI debe generar índices y metadatos. La firma debe estar aislada de workflows que ejecutan código de PR. La clave privada no se guarda en el repositorio ni en servidores NOVA. Un secreto ordinario de Actions no se considera automáticamente una custodia suficientemente aislada.

## Frescura de metadatos
Incluir Origin, Label, Suite, Codename, Architectures, Components, Date, Valid-Until y hashes SHA-256. Definir Valid-Until equilibrando protección anti-replay con equipos desconectados. El canal offline usará un bundle firmado propio y no dependerá de metadatos APT caducados.

## Canal offline
El bundle será específico para distribución/base y arquitectura e incluirá el paquete NOVA y la clausura completa de dependencias Debian. Se verificará antes de instalar y no intentará descargar desde WAN. La confianza inicial de la clave se establece por separado. Ver DEBIAN_PACKAGE_DESIGN.md.

## Pruebas requeridas
- InRelease válido, alterado, ausente y expirado.
- Clave equivocada, firma removida y metadatos alterados.
- Hash de Packages y del .deb.
- Cliente APT con Signed-By y sin trusted=yes.
- Upgrade y cambio de versión.
- Repositorio offline/local sin WAN.
- Replay de metadatos antiguos y política Valid-Until.
- amd64/arm64 y cada SO/base objetivo por separado.

## Estado
Arquitectura aprobada el 2026-12-04. Aún no existen configuración Pages, clave, workflow, repositorio APT publicado ni pruebas de instalación.
