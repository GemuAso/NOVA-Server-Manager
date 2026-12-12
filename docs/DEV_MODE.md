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
