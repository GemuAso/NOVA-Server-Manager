# Modo de desarrollo nativo

## Propósito

Ejecutar y observar NOVA directamente en un host Linux real antes de terminar el instalador. Esta modalidad es exclusiva para desarrollo y no representa una instalación de producción.

## Alcance inicial

La primera versión implementa una API y dashboard de monitorización **solo lectura**:
- Datos generales del sistema, CPU, uptime, memoria, carga y filesystem raíz.
- Interfaces y rutas mediante consultas `ip -j`.
- Servicios activos mediante `systemctl list-units`.
- Estado de Docker y contenedores mediante `docker info` y `docker ps`.
- Endpoints JSON y dashboard HTML local.

No modifica red, systemd, Docker, firewall, archivos ni configuración. Los comandos externos son consultas fijas, sin shell, con timeout y límites de salida.

## Ejecución

Requisitos exclusivos de desarrollo: Linux con Python 3.12 disponible y conexión a Internet la primera vez para descargar wheels. El launcher crea `.venv/` dentro del checkout e instala `requirements-lock.txt` con `--require-hashes`. No instala paquetes globales, no usa sudo, no crea unidades systemd y no modifica el Python del host.

Desde la raíz del repositorio:

~~~bash
bash dev/run.sh
~~~

Por defecto escucha únicamente en `127.0.0.1:8766`. Para consultarlo desde otro equipo, se recomienda abrir un túnel SSH desde ese equipo:

~~~bash
ssh -L 8766:127.0.0.1:8766 usuario@servidor
~~~

Después abrir `http://127.0.0.1:8766`. No cambiar el bind a `0.0.0.0` ni exponer el modo de desarrollo en LAN/Internet: todavía no tiene autenticación.

Detener con Ctrl+C. Para retirar el entorno de desarrollo basta eliminar `.venv/` dentro del checkout; no existe desinstalador porque no se instala en el sistema.

## Seguridad y limitaciones

- Ejecutar como usuario normal, nunca como root.
- Si el usuario no tiene acceso al socket Docker, NOVA reporta Docker como no disponible/acceso denegado; no eleva privilegios.
- systemd e `ip` pueden no estar disponibles en entornos no compatibles; se reportan como no disponibles.
- El dashboard no tiene autenticación; el bind loopback es obligatorio.
- La información se consulta en cada petición; no se conserva ni envía a terceros.
- Esto no valida el instalador, runtime privado de producción, unidad systemd ni operaciones privilegiadas.

## Criterios de aceptación del primer smoke test

1. El launcher crea/usa `.venv/` dentro del checkout y no llama a sudo/apt ni cambia servicios o red.
2. La aplicación escucha solo en `127.0.0.1:8766`.
3. `/api/health` devuelve `status=ok` y `mode=development-read-only`.
4. Los endpoints de sistema, red, servicios y Docker devuelven JSON estable aunque un subsistema no esté disponible.
5. El dashboard `/` responde HTTP 200.
6. Las pruebas unitarias y de sintaxis pasan en CI.

La ejecución en el AMD debe registrarse separadamente con el commit exacto. No se declara validada hasta disponer de esa evidencia.


## Evidencia CI — 2026-12-12

- Run 1, commit `90010c7a108a4a68ef7117dfdb1f321333b9d71a`: PASS en GitHub Actions (Ubuntu 24.04 x86_64); instalación de dependencias con hashes, compilación Python, pruebas iniciales de collectors y sintaxis Bash. La revisión posterior del launcher detectó que las variables de ruta/puerto estaban escapadas literalmente; el smoke test de sintaxis no detectó ese defecto. No considerar este primer run evidencia del arranque funcional.
- Run 2, commit `96a0b9c5c4d9ee8bd36676e9b10484dd5d94a294`: PASS; dependencias fijadas, sintaxis Python, tests iniciales y sintaxis del launcher corregido. URL: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/48999411243.
- Run 3, commit `57a0d8bb3896aa0794297dfafe9ce78c561db65f`: PASS; dependencias fijadas con `--require-hashes`, compilación Python, seis pruebas unitarias (collectors, health y dashboard) y sintaxis del launcher. URL: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/48999414354.
- Los tres runs se ejecutaron en runners efímeros GitHub-hosted, no en el servidor AMD. Acreditan smoke tests en Ubuntu 24.04 x86_64, no la ejecución en Linux Mint 22.3 ni la lectura correcta de datos reales del AMD.
- Siguiente validación pendiente: despliegue temporal del modo desarrollo en el AMD como usuario normal, bind loopback, sin sudo, sin unidad systemd y sin acciones mutantes. El usuario autorizó expresamente esta validación de desarrollo; no equivale a autorizar una instalación productiva.


## Evidencia CI de la rama limpia — 2026-12-12

- Run inicial de la rama limpia: PASS en Ubuntu 24.04 x86_64, commit `83c0ae150690e9d090e93ca046743e7919380d40`. Instalación de dependencias con hashes, compileall, seis pruebas unitarias y sintaxis Bash. URL: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/48999620197.
- Run HTTP ampliado: PASS, commit `1a326d6a79ebffccba0422ce2fd227af2326f6bd`. Además de las comprobaciones anteriores, inició Uvicorn en loopback y comprobó por HTTP `/api/health`, `/api/system`, `/api/network`, `/api/services`, `/api/docker`, `/api/overview` y dashboard `/`. URL: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/48999706374.
- Alcance: CI demuestra que la aplicación arranca y responde en Ubuntu 24.04 x86_64 de GitHub Actions. No demuestra todavía que los collectors reflejen correctamente el servidor AMD ni que el acceso Docker del usuario esté permitido.
- Ningún run se ejecutó en el AMD. La prueba real autorizada en Linux Mint 22.3 sigue pendiente.


## Evidencia CI de módulos administrativos — 2026-12-12

- Workflow manual `Native development mode smoke tests`, run #44 **PASS**: https://github.com/GemuAso/NOVA-Server-Manager/actions/runs/49005619419.
- Rama/commit probado: `feature/admin-modules-phase1`, `6895d1a43d441f02e8e9c7498b17854b2712058b`.
- Runner GitHub-hosted Ubuntu 24.04 x86_64; CPython 3.12.16 provisionado por `actions/setup-python@v5`.
- Resultado: instalación de dependencias fijadas con `--require-hashes`, compileall, 17/17 pruebas unitarias, arranque FastAPI, smoke HTTP de health/system/network/services/docker/overview/systemd units/network diagnostics/dashboard y `bash -n dev/run.sh`: PASS.
- Este run valida el código de la rama en CI. No se ejecutó en el AMD, no valida datos reales ni permisos Docker del host y no demuestra runtime privado/instalación del producto.
- Próximo paso separado: validación manual read-only en AMD, únicamente como usuario normal, loopback, sin sudo, sin unidad persistente y sin mutaciones. No equivale a instalar NOVA productivamente.
