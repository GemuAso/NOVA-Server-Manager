# Seguridad del repositorio y publicación de NOVA

## Objetivo
El repositorio de código y el repositorio APT forman parte de la cadena de suministro. La publicación requiere cambios revisados, pruebas y autorización de firma/publicación separada.

## Repositorio actual
Se conserva GemuAso/NOVA-Server-Manager. No se crea un segundo repositorio en esta etapa. Separar el sitio APT se reconsiderará si se requieren permisos administrativos, aislamiento de publicación o retención independientes.

La publicación del sitio se separará del código fuente mediante un workflow y GitHub Pages. No almacenar .deb de producción, claves privadas ni tokens en la rama de desarrollo.

## Controles requeridos
1. Proteger main y refs de release: impedir force-push y borrado; exigir PR y revisión independiente cuando el plan lo permita.
2. Restringir quién crea/mueve tags de release y quién aprueba despliegues.
3. GitHub Actions con permisos mínimos explícitos; contents: read por defecto y permisos de publicación solo en el job correspondiente.
4. Fijar acciones de terceros por SHA completo, no por tags mutables.
5. No exponer secretos a workflows pull_request ni ejecutar código no confiable con permisos de publicación.
6. Usar environment protegido para Pages/deploy, con aprobación requerida cuando esté disponible.
7. Tratar cambios en .github/workflows, scripts de build, empaquetado, índices y Pages como cambios sensibles.
8. Revisar dependencias y fijar versiones de herramientas de build.
9. Registrar artefactos, hashes, commit fuente, workflow run, aprobaciones y huella de clave.
10. Publicar artefactos inmutables por versión.

## Clave OpenPGP APT
- Crear clave dedicada a NOVA APT, distinta de claves personales.
- La clave privada nunca se guarda en Git, servidor AMD, artefactos públicos ni logs.
- No usar un secreto ordinario de Actions como firmante sin aprobación explícita de ese modelo de riesgo. Preferir firma offline, HSM o servicio aislado que autorice commit/tag y hashes.
- Publicar clave pública y huella completa por canales que permitan verificar la primera confianza.
- Los clientes usarán un keyring dedicado y Signed-By; nunca apt-key ni trusted=yes.
- Definir expiración, rotación, revocación, recuperación y migración de keyring antes del primer release.

## GitHub Pages / APT
- Mantener el repositorio APT separado de la rama fuente mediante despliegue Pages.
- CI construye .deb, Packages, Release e InRelease.
- Firmar Release con clave protegida y desplegar solo el conjunto completo y coherente.
- Evitar estados parciales mediante publicación atómica.
- Definir Valid-Until para mitigar replay de metadatos antiguos y evaluar su efecto en clientes desconectados.
- Los paquetes descargados y bundles offline deben seguir disponibles localmente aunque Pages no esté disponible.

## Estado
No se ha inspeccionado ni configurado protección de ramas, Pages, environments, reglas de tags o permisos Actions. Este documento especifica el objetivo, no afirma que esos controles estén activos.
