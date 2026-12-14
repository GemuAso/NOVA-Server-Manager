# Bootstrap confiable y formato del paquete NOVA

**Estado:** diseño en desarrollo; primera especificación registrada, pendiente de revisión y pruebas.  
**Fecha:** 2026-12-04.  
**Alcance:** especificación previa a la implementación del verificador, el bootstrap y el paquete autónomo.

Este documento define cómo debe comenzar una instalación NOVA sin exigir que el administrador instale herramientas adicionales en el host. No describe una funcionalidad ya implementada.

## 1. Objetivos obligatorios

1. El usuario no instala Python, pip, Git, OpenSSL, compiladores, gestores de paquetes ni dependencias propias de NOVA.
2. El instalador contiene o transporta temporalmente todas las herramientas que necesita para autenticar el paquete.
3. La firma digital se verifica antes de extraer o ejecutar cualquier componente del paquete.
4. El SHA-256 y el tamaño del archivo se contrastan con datos cubiertos por la firma.
5. El contenido se valida antes de realizar cambios persistentes.
6. Una vez instalado, el servicio NOVA no depende del bootstrap ni de OpenSSL.
7. El mismo paquete autenticado se instala tanto desde GitHub Releases como desde un archivo local/offline.
8. Un fallo de autenticación, integridad, compatibilidad o extracción segura detiene la instalación sin continuar parcialmente.

## 2. Vocabulario y componentes

- **Bootstrap:** punto de entrada pequeño y confiable que el usuario ejecuta. Incluye el instalador inicial, el verificador OpenSSL, la clave pública de confianza y la lógica mínima de comprobación.
- **Manifiesto:** documento de metadatos del paquete que se firma digitalmente.
- **Firma detached:** archivo separado que contiene la firma Ed25519 de los bytes exactos del manifiesto.
- **Paquete NOVA:** archivo autónomo .tar.gz que contiene aplicación, runtime privado, dependencias y recursos de instalación.
- **Clave de firma:** clave privada mantenida fuera del repositorio y de los equipos de instalación. Nunca se distribuye.
- **Clave pública anclada:** clave pública incluida en el bootstrap confiable; no se acepta una clave proporcionada únicamente por el paquete que se está verificando.

## 3. Flujo de confianza propuesto

### 3.1 Entrada online

1. El usuario obtiene el bootstrap de un activo versionado de GitHub Releases mediante HTTPS.
2. El bootstrap contiene una versión de OpenSSL aprobada para el proyecto y la clave pública Ed25519 fijada.
3. El bootstrap descarga el manifiesto, la firma y el paquete de la misma release.
4. Verifica la firma del manifiesto con la clave pública incorporada.
5. Solo si la firma es válida, interpreta el manifiesto y comprueba nombre esperado, producto, versión, objetivo, arquitectura, tamaño y SHA-256 del paquete.
6. Solo después de superar todas las comprobaciones permite la extracción segura y la instalación.

La autenticidad inicial del propio bootstrap es una frontera distinta de la firma del paquete. En el primer diseño, la descarga HTTPS desde el repositorio oficial de GitHub es el canal de confianza inicial. Esto protege el transporte mediante TLS, pero no protege por sí solo frente a una toma de control de la cuenta o del repositorio. No afirmar que la firma del paquete autentica retroactivamente el bootstrap.

### 3.2 Entrada offline

El usuario dispone localmente de:
- bootstrap correspondiente a la arquitectura;
- manifiesto;
- firma detached;
- paquete NOVA.

Se ejecuta exactamente el mismo proceso de verificación e instalación que en modo online. No se permite omitir la firma por tratarse de una instalación offline.

La autenticidad del bootstrap offline debe resolverse mediante una huella verificada por un canal independiente o mediante un mecanismo de confianza equivalente, definido antes del release público. Un checksum que se entrega junto al bootstrap por el mismo medio no constituye por sí solo una raíz de confianza independiente.

### 3.3 Límite de confianza

La clave pública no puede provenir únicamente del manifiesto, del paquete ni de otro archivo no autenticado de la misma descarga. Debe residir en el bootstrap previamente confiable. La rotación de claves requiere una transición autenticada por una clave ya confiable o una nueva distribución de bootstrap cuya autenticidad se valide por el mecanismo de confianza inicial.

La firma del manifiesto autentica el paquete descrito por ese manifiesto; no autentica automáticamente el bootstrap que verifica la firma. Esta distinción debe mantenerse en la documentación, mensajes de instalación y modelo de amenazas.

## 4. OpenSSL dentro del bootstrap

### Decisión aprobada

OpenSSL se utiliza exclusivamente para la verificación previa a la instalación. Debe venir incluido dentro del bootstrap, ejecutarse desde un directorio temporal controlado y no instalarse globalmente ni quedar como dependencia del servicio.

El usuario no debe instalar OpenSSL mediante APT, ni reemplazar la versión del sistema. La instalación de NOVA no debe modificar la instalación criptográfica existente del host.

### Estado técnico

El proyecto OpenSSL publica código fuente y recomienda normalmente usar binarios enlazados a bibliotecas compartidas del proveedor/distribución; el upstream no distribuye el toolkit oficial como binarios Linux listos para integrar. Por tanto, NOVA debe evaluar una compilación propia y reproducible por arquitectura, en vez de descargar un ejecutable arbitrario de terceros. Fuentes: https://openssl-library.org/source/ y https://github.com/openssl/openssl/blob/master/README.md.

La serie OpenSSL 3.5 es una rama LTS upstream. Para la primera prueba de concepto se selecciona **OpenSSL 3.5.10** (publicada el 2026-12-01) como candidata, no como fijación de producción. El activo oficial openssl-3.5.10.tar.gz publica SHA-256 `809c73022dfbda5dc7c6c6908cb838d59cbbace61c02f4e6b5cbf0b3c456ca03`; la release incluye firma detached PGP. La fuente debe verificarse con SHA-256 y firma PGP usando el certificado upstream cuya huella primaria publicada es `B146647E45A7B33947AB226B2A2C87D161692D40`. La versión definitiva debe mantenerse en una rama LTS soportada, con procedencia, checksum, licencia, avisos y política de actualización de seguridad. Fuentes: https://openssl-library.org/source/ y https://github.com/openssl/openssl/releases/tag/openssl-3.5.10.

### Estrategia de construcción a evaluar

- Construir OpenSSL desde un tarball oficial de fuente y verificar su firma PGP y SHA-256 upstream antes de compilar.
- Primera prueba de concepto: x86_64 sobre Ubuntu 24.04 CI, con bibliotecas OpenSSL estáticas (`no-shared`) y dependencias de sistema limitadas a la libc y componentes base de la plataforma objetivo.
- Comprobar las dependencias dinámicas reales con `ldd`; no se aceptan `libcrypto`/`libssl` externas ni bibliotecas ausentes. Si la base glibc mínima no es compatible entre Mint 22.x y Ubuntu 24.04, evaluar una compilación musl estática.
- Tras superar x86_64, repetir la construcción nativa para ARM64/aarch64; no declarar esa arquitectura cubierta por un build cruzado o por inferencia.
- Deshabilitar componentes no necesarios para la verificación, manteniendo únicamente las funciones requeridas y los proveedores criptográficos necesarios.
- No distribuir módulos externos de proveedores ni configuraciones que hagan que Ed25519 dependa de módulos descargados.
- Registrar toolchain, opciones de compilación, versión, hashes, SBOM/licencias y resultado de pruebas.
- Verificar con ldd cuando aplique y con pruebas en los sistemas objetivo; un resultado estático aparente no sustituye las pruebas reales de ejecución.

Esta estrategia es una hipótesis técnica, no una decisión de implementación. OpenSSL upstream documenta que Ed25519 usa firma/verificación pura, sin digest externo, y que pkeyutl opera en modo de una sola pasada. En OpenSSL 3.0, la verificación de Ed25519 requiere -rawin y no debe especificarse -digest. Fuente: https://docs.openssl.org/3.0/man1/openssl-pkeyutl/.

Comando candidato para la prueba de concepto (no usar todavía en producción):

~~~bash
openssl pkeyutl -verify \
  -pubin -inkey nova-release-ed25519.pub.pem \
  -rawin -in manifest.json \
  -sigfile manifest.sig
~~~

La prueba de concepto debe confirmar el comportamiento exacto con la versión compilada y con una firma válida, una firma alterada, un manifiesto alterado y una clave incorrecta. El código final debe comprobar el código de salida, no interpretar texto localizado de consola.

## 5. Formato de activos de una release

Propuesta de activos separados:

~~~text
nova-bootstrap-<version>-linux-x86_64.tar.gz
nova-bootstrap-<version>-linux-aarch64.tar.gz
nova-manifest-<version>-<target>-<arch>.json
nova-manifest-<version>-<target>-<arch>.sig
nova-<version>-<target>-<arch>.tar.gz
~~~

La release solo publica las arquitecturas y plataformas cuyos activos hayan superado sus pruebas. El paquete .tar.gz no contiene su propia firma como fuente de confianza; manifiesto y firma son activos externos para evitar referencias circulares.

El bootstrap contiene, como mínimo:

~~~text
bootstrap/
  bin/nova-installer
  bin/openssl
  trust/release-ed25519.pub.pem
  LICENSES/
~~~

El layout es conceptual y puede cambiar durante la implementación, sin cambiar los invariantes de seguridad.

### Herramientas y requisitos del host

La regla de producto es que el usuario no tenga que instalar herramientas adicionales para ejecutar el instalador o NOVA. Los únicos requisitos externos permitidos serán componentes base de las plataformas oficialmente objetivo, definidos y comprobados por el preflight (por ejemplo, systemd y una shell base compatible). No se debe convertir OpenSSL, curl, wget, Python, pip, Git, compiladores, gestores de paquetes ni bibliotecas Python en requisitos que el usuario deba instalar manualmente.

El bootstrap debe incluir el cliente HTTPS necesario para el modo online y el verificador criptográfico. La extracción debe usar un componente controlado por NOVA o una herramienta incluida en el bootstrap; no debe depender de que el usuario instale un extractor adicional. Si alguna utilidad base del sistema se utiliza por diseño, debe figurar explícitamente en la matriz de requisitos y verificarse automáticamente antes de iniciar la instalación. La ausencia de una herramienta no puede resolverse silenciosamente con APT/PyPI.

## 6. Manifiesto firmado

El manifiesto será UTF-8 y tendrá un esquema versionado. La firma cubre los bytes exactos del archivo, incluidos espacios y saltos de línea. El verificador no debe parsear y volver a serializar el JSON antes de verificarlo.

Campos mínimos propuestos:

- schema_version: versión del esquema.
- product: identificador fijo nova-server-manager.
- release_version: versión NOVA exacta.
- target_id: identificador cerrado de plataforma/base compatible.
- architecture: x86_64 o aarch64.
- artifact: nombre exacto del paquete.
- artifact_size: tamaño exacto en bytes.
- artifact_sha256: SHA-256 hexadecimal del paquete.
- runtime: nombre, versión y variante del runtime privado.
- bootstrap_min_version: versión mínima del bootstrap.
- key_id: identificador de la clave que firmó el manifiesto.

El esquema final debe rechazar campos obligatorios ausentes, tipos incorrectos, valores duplicados ambiguos, versiones no soportadas, objetivos no coincidentes, nombres de archivo inesperados y valores fuera de límites. La lista de claves autorizadas se resuelve en el bootstrap, nunca en el paquete.

## 7. Secuencia obligatoria de verificación

1. Validar argumentos, arquitectura y formato básico de los activos sin ejecutar su contenido.
2. Validar que el bootstrap y su verificador corresponden a una versión admitida.
3. Verificar la firma Ed25519 sobre los bytes exactos del manifiesto.
4. Solo después de una firma válida, analizar y validar el esquema del manifiesto.
5. Comparar producto, versión, objetivo, arquitectura y nombre esperado con la solicitud de instalación.
6. Verificar tamaño y SHA-256 del paquete con el OpenSSL incluido.
7. Validar la estructura TAR antes de extraer.
8. Extraer a un directorio temporal aislado y validar permisos/propietarios y hashes internos si el manifiesto los incorpora.
9. Ejecutar el instalador del paquete únicamente después de superar todas las comprobaciones.
10. Aplicar cambios persistentes de forma idempotente, auditable y con recuperación ante fallo.

Ante cualquier error, abortar sin ejecutar contenido del paquete. El directorio temporal se elimina de forma segura. No borrar ni sobrescribir instalaciones anteriores durante la fase de validación.

## 8. Extracción segura

La verificación de firma y hash no elimina riesgos de extracción. El extractor debe rechazar, como mínimo:

- rutas absolutas;
- componentes de ruta .. o escapes del directorio destino;
- enlaces simbólicos o hard links que escapen del destino;
- dispositivos, sockets, FIFO y tipos de entrada no requeridos;
- nombres duplicados o colisiones ambiguas;
- archivos fuera de los límites de tamaño/cantidad definidos;
- archivos que intenten escribir fuera del staging.

No extraer directamente sobre /opt/nova. Primero validar y extraer a staging temporal; la promoción al destino final ocurre solo tras validar el contenido completo.

## 9. Política de fallos y resultados de pruebas

Antes de cada prueba se documentarán: hipótesis, criterio de aceptación, procedimiento, plataforma/arquitectura, riesgos y resultado esperado.

- **PASS:** registrar evidencia, alcance y limitaciones; actualizar contexto y roadmap cuando corresponda; continuar al siguiente paso dependiente.
- **FAIL:** registrar el error y evidencia; detener la línea de trabajo afectada; preguntar al usuario si desea continuar investigando/corrigiendo o dejarla hasta ese punto.
- **INCONCLUSIVE:** registrar qué impidió concluir; detener la línea afectada y consultar al usuario.
- **BLOCKED:** registrar la condición bloqueante; no simular ni sustituir la prueba por una prueba no equivalente; consultar al usuario antes de continuar.
- Cada repetición es un resultado separado. No borrar el registro del intento fallido cuando una repetición posterior pase.
- No continuar con implementación que dependa de una prueba fallida, inconclusa o bloqueada hasta que el usuario decida continuar.

Esta regla se aplica a pruebas locales, CI, seguridad, compatibilidad, empaquetado, instalación y operación. Los comandos rutinarios de lectura que no constituyan una prueba ni cambien una decisión no necesitan un registro individual.

### Plan de aceptación de la prueba de concepto OpenSSL 3.5.10 (x86_64)

La prueba se ejecutará en CI aislado, sin instalar nada en el servidor del usuario. PASS requiere cumplir todos los puntos:

1. La fuente oficial coincide con el SHA-256 fijado y la firma PGP valida con la clave upstream esperada.
2. La compilación genera el ejecutable OpenSSL 3.5.10 con bibliotecas OpenSSL estáticas.
3. `ldd` no muestra `libcrypto` ni `libssl` externas y no informa bibliotecas ausentes.
4. Una firma Ed25519 válida se verifica correctamente; un manifiesto modificado y una firma incorrecta se rechazan.
5. SHA-256 del contenido de prueba `abc` coincide con el vector conocido `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`.
6. La prueba no instala ni modifica paquetes o configuraciones del host.

Este PASS solo valida el build y las operaciones criptográficas en el runner x86_64 usado. No certifica aún Mint, Ubuntu Server, ARM64, el bootstrap completo ni la instalación NOVA. Si un criterio falla o no puede comprobarse, se aplica la puerta de decisión de la sección 9 y no se continúa con trabajo dependiente.

## 10. Criterios de aceptación antes de un primer release

- [ ] Bootstrap x86_64 autenticable por el canal de confianza documentado.
- [ ] Bootstrap ARM64 autenticable por el canal de confianza documentado.
- [ ] OpenSSL portable incluido y sin dependencias no disponibles en cada plataforma objetivo.
- [ ] Verificación Ed25519 positiva.
- [ ] Rechazo de firma alterada, manifiesto alterado y clave no autorizada.
- [ ] Verificación SHA-256 positiva y rechazo de paquete alterado.
- [ ] Rechazo de manifiesto con producto/versión/arquitectura/target incorrectos.
- [ ] Rechazo de TAR malicioso y rutas de escape.
- [ ] Instalación local offline y online con resultado funcional equivalente.
- [ ] Ninguna instalación de paquetes del sistema ni modificación del OpenSSL del host.
- [ ] Servicio instalado arranca sin invocar OpenSSL ni el bootstrap.
- [ ] Pruebas en Linux Mint 22.x y Ubuntu Server 24.04, x86_64; ARM64 se certifica solo con hardware/VM representativo y pruebas ejecutadas.
- [ ] Documentación y release notes reflejan exactamente los resultados obtenidos.

## 11. Pendientes que requieren resolución antes de implementar

1. Definir cómo se autentica inicialmente el bootstrap, especialmente para instalaciones offline, y documentar el canal alternativo de verificación de huella.
2. Construir una prueba de concepto de OpenSSL portable/estático en x86_64 y ARM64; confirmar dependencias reales y tamaño.
3. Definir e implementar el transporte HTTPS incluido en bootstrap y el extractor seguro incluido/controlado por NOVA, sin pedir herramientas adicionales al usuario.
4. Definir la versión OpenSSL exacta y su política de parches.
5. Cerrar el esquema del manifiesto, codificación de clave pública y formato de firma.
6. Definir rotación/revocación de claves y versiones mínimas de bootstrap.
7. Implementar verificación y extracción segura en un entorno temporal.
8. Ejecutar la matriz de pruebas antes de declarar el formato validado.


### Ejecución inicial de la prueba de concepto OpenSSL — 2026-12-04

- Commit de los scripts: `f342b6433fc64a751d166dab1a283376ee327ce3`.
- Alcance de sintaxis: PASS. Se ejecutó `bash -n` sobre copias temporales de los contenidos de `scripts/build_openssl_verifier.sh` y `tests/bootstrap/test_openssl_verifier.sh` recuperados de ese estado de `main`, en un entorno de desarrollo Debian 13 x86_64. Esto acredita únicamente sintaxis Bash de esos contenidos.
- Ejecución de compilación: BLOCKED antes de iniciar. El entorno aislado de esta sesión no pudo resolver `github.com` al intentar obtener el repositorio/fuentes (`Could not resolve host: github.com`). No se descargó ni compiló OpenSSL, no se verificó la firma PGP upstream y no se ejecutaron las pruebas Ed25519, SHA-256 ni de linkage.
- CI: no se observó ninguna ejecución de GitHub Actions asociada al commit; por tanto, no hay resultado de CI que pueda considerarse PASS o FAIL. No se atribuye la ausencia de ejecución a una causa concreta.
- No se modificó ningún equipo del usuario ni se instalaron paquetes. Las dependencias de compilación declaradas pertenecen únicamente al runner de CI.
- Estado: los scripts y el workflow están incorporados, pero la prueba de concepto completa permanece BLOCKED por falta de un runner con acceso a las fuentes. No declarar OpenSSL integrado, portable o validado.
- Próximo paso sujeto a decisión del usuario: reanudar la validación en un entorno de CI con acceso a GitHub o dejar esta línea pausada. Conforme a la puerta de pruebas, no avanzar con la integración del binario hasta resolver este bloqueo.


### Reejecución OpenSSL 3.5.10 en CI x86_64 — 2026-12-12

- Resultado: **PASS para la prueba de concepto en GitHub-hosted Ubuntu 24.04.5 x86_64**. Run `48996101682`, commit `e2c49b8b60bfec2175e253d077cf311eff731e7f`.
- La fuente `openssl-3.5.10.tar.gz` coincidió con SHA-256 `809c73022dfbda5dc7c6c6908cb838d59cbbace61c02f4e6b5cbf0b3c456ca03`; GPG indicó firma válida y fingerprint primario `B146647E45A7B33947AB226B2A2C87D161692D40`.
- La primera ejecución de CI había fallado porque la ruta de salida relativa se evaluaba desde el directorio fuente temporal. La corrección crea y canoniza `OUTPUT_DIR` antes del cambio de directorio. El build posterior produjo el ejecutable en la ruta esperada.
- Pruebas funcionales: OpenSSL 3.5.10; verificación Ed25519 válida; rechazo del manifiesto alterado; rechazo de firma con clave equivocada; SHA-256 del vector `abc`; `ldd` sin `libcrypto`/`libssl` dinámicas ni bibliotecas ausentes. La carga del artefacto también terminó correctamente.
- El resultado de `ldd` muestra `libc.so.6` y el cargador dinámico del sistema. Por tanto, el resultado no prueba un ejecutable estático independiente de la libc ni compatibilidad universal. La hipótesis probada es ausencia de dependencias OpenSSL dinámicas en el runner indicado.
- Artefacto: `nova-openssl-verifier-3.5.10-linux-x86_64`, artifact ID `16625594959`, tamaño 3,297,607 bytes, retención 14 días. No es un GitHub Release ni forma todavía parte de un paquete NOVA.
- Todas las pruebas se ejecutaron en GitHub Actions. No se requiere que el usuario instale OpenSSL, compiladores, GPG o paquetes de build; estos se instalan solo en el runner efímero. No se ejecutó nada en el servidor funcional.
- Alcance no cubierto: ARM64/aarch64, bootstrap autenticado, transporte HTTPS incluido, extracción segura, esquema final del manifiesto, firma de release, paquete autónomo NOVA e instalación online/offline.

## Evidencia CI de OpenSSL 3.5.10 en x86_64 y ARM64 — 2026-12-12

Run #20 del workflow `openssl-verifier-poc.yml`, commit `79433a6e84ab5b2e7027be8d79fc11dd65db6882`: ambos jobs nativos finalizaron `success`. El script compiló el verificador para `linux-x86_64` y `linux-aarch64`; las pruebas aceptaron la firma Ed25519 válida, rechazaron las firmas/casos negativos, validaron el vector SHA-256 `abc` y comprobaron dependencias.

- x86_64 artifact ID `16625892379`; ZIP SHA-256 `c8169ba8aaed9e72679ebb140f74b8ef8cefbe8e5dbb171e75dd42ba640478d2`.
- aarch64 artifact ID `16626391746`; ZIP SHA-256 `f5565e8224c7716f04c5bdb5df8d4bb0299f46e1e6127a5439ebe9d0370e1373`.
- Los binarios no requieren `libcrypto`/`libssl` compartidas, pero dependen de la libc y del cargador nativos. No son binarios universales para cualquier Linux.
- Artefactos de CI con retención de 14 días; no son releases ni paquete final NOVA.
- Ejecución/logs: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/48996567441.

La prueba no valida autenticidad inicial del bootstrap, extracción segura, esquema/manifiesto final, firma del paquete, integración de instalación ni operación offline. No se instaló ni ejecutó nada en los equipos del usuario. La integración debe esperar la revisión de seguridad y las pruebas de bootstrap en entorno aislado.



## Evidencia CI adicional — 2026-12-12

- Run #20 validó build y pruebas criptográficas/linkage en runners nativos x86_64 y ARM64: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/48996567441.
- Run #26 validó además en ambas arquitecturas que las tres descargas de fuente en el script exigen HTTPS tanto para la URL inicial como para redirecciones y TLS 1.2 mínimo. Ambos jobs terminaron PASS: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/48997686628. Commit `fcad5d03e70c0748e5d6d45c201a77851873ea74`.
- El control CI comprueba las opciones declaradas en el script; no simula un servidor de redirección malicioso ni prueba el comportamiento extremo a extremo del bootstrap.
- Sigue sin resolverse la autenticidad inicial offline del bootstrap. La firma del manifiesto no autentica retroactivamente el bootstrap. Tampoco están implementadas ni validadas la extracción segura y la integración en `install.sh`.
- El binario POC depende de libc y del cargador nativos; no se debe describir como universalmente estático/portable.
