# Estándares de documentación y continuidad

Este documento define cuándo y cómo se actualiza la documentación de NOVA. Es obligatorio para desarrolladores y asistentes de IA.

## 1. Fuente de verdad

- El código y las pruebas determinan qué está realmente implementado y qué funciona.
- docs/PROJECT_CONTEXT.md conserva decisiones, restricciones, estado verificado y contexto para retomar el proyecto.
- docs/ROADMAP.md refleja hitos y trabajo pendiente.
- docs/INSTALLER_DESIGN.md contiene las reglas específicas del instalador.
- AGENTS.md contiene instrucciones permanentes para asistentes y agentes.
- Este documento establece el proceso de mantenimiento documental.
- El historial de Git registra cuándo y por qué cambió cada artefacto.

Si hay contradicción, no asumir que la documentación prevalece sobre el código: investigar, reportar la diferencia y corregir los documentos o la implementación según la decisión aprobada.

## 2. Cuándo actualizar

La documentación se actualiza en el mismo cambio lógico que el código o decisión correspondiente, antes de considerar terminada la tarea:

| Evento | Actualización requerida |
|---|---|
| Comando rutinario que no cambia estado ni decisión | No requiere registro individual |
| Prueba que valida o descarta un requisito | Registrar resultado, entorno, alcance y limitaciones en el contexto; actualizar roadmap si cambia una tarea |
| Error, regresión o falso positivo/falso negativo | Registrar el hallazgo y su estado; actualizar diseño si afecta criterios técnicos |
| Decisión nueva o cambio de requisito aprobado | Actualizar contexto maestro y documento técnico afectado |
| Funcionalidad implementada | Actualizar contexto y roadmap; marcar implementada, no validada |
| Prueba automatizada/manual ejecutada | Registrar comando o método, versión/commit, entorno, resultado y alcance |
| Hito completado | Actualizar roadmap, contexto y versión cuando corresponda |
| Cambio de dependencias, seguridad, compatibilidad o distribución | Actualizar manifiestos/diseño/contexto y notas de versión |
| Release | Actualizar VERSION, changelog/notas de release y estado de soporte |

No registrar cada comando de exploración ni copiar salidas completas de terminal si basta un resumen reproducible. No registrar datos privados del host.

## 3. Estados permitidos

Usar estos términos de forma consistente:

- Propuesto: alternativa en evaluación; no es compromiso aprobado.
- Aprobado: decisión de producto aceptada, todavía no necesariamente implementada.
- En desarrollo: existe trabajo en curso, no terminado.
- Implementado: código incorporado; no implica que haya sido probado.
- Probado: se ejecutó una prueba concreta y se registró su resultado y entorno.
- Validado: superó los criterios de aceptación definidos para el alcance y matriz indicados.
- Bloqueado: existe una condición que impide avanzar.
- Descartado: decisión explícita de no continuar con esa opción.

No usar “compatible”, “soportado”, “seguro” o “validado” como sinónimos de “el script terminó sin error”. Una prueba parcial no certifica el producto completo.

## 4. Estándar mínimo de registro de pruebas

Cada registro significativo debe indicar:

1. Fecha (ISO 8601, YYYY-MM-DD).
2. Componente y versión/commit probado.
3. Plataforma y versión; arquitectura.
4. Tipo de entorno relevante (headless/desktop, VM/físico si importa).
5. Comando o procedimiento reproducible.
6. Resultado observado (PASS, FAIL, INCONCLUSIVE o BLOCKED).
7. Alcance exacto de lo que demuestra.
8. Limitaciones, incidencias y siguiente acción.

No incluir IP públicas/privadas, SSID, nombres de usuario, tokens, claves, rutas privadas ni otros datos identificables del host, salvo que sean imprescindibles y el usuario autorice expresamente su publicación. Preferir etiquetas como mint-test-host.

## 5. Estándar de cambios y Git

- Un cambio lógico debe incluir código, pruebas y documentación afectada en el mismo conjunto de commits, siempre que sea viable.
- Mensajes de commit breves, imperativos y descriptivos; en inglés para mantener consistencia técnica del repositorio.
- No mezclar refactorizaciones no relacionadas.
- No actualizar VERSION por cada cambio menor. Seguir SemVer cuando exista una versión estable; durante desarrollo usar pre-release coherentes.
- Mantener main en estado coherente; no declarar completado un hito si hay pruebas obligatorias pendientes.
- Los asistentes deben inspeccionar el estado Git antes de modificar archivos y no sobrescribir cambios locales del usuario.
- Nunca publicar secretos ni datos privados del equipo de pruebas.

## 6. Revisión antes de cerrar una tarea

Antes de informar que una tarea terminó:

- Revisar el diff y el estado de Git.
- Ejecutar pruebas estáticas/lint/sintaxis pertinentes.
- Ejecutar pruebas funcionales no destructivas disponibles.
- Comprobar que documentación y código no se contradicen.
- Registrar pruebas reales; distinguir las ejecutadas por el usuario de las ejecutadas por CI/desarrollador.
- Identificar claramente qué queda pendiente.
- Publicar cambios solo en el repositorio autorizado y reportar el commit.

Si no se puede ejecutar una prueba, declararla pendiente; nunca inferir que pasó.

## 7. Mantenimiento de contexto para IA

Al comenzar una sesión:
1. Leer AGENTS.md, este documento y docs/PROJECT_CONTEXT.md.
2. Leer roadmap y diseño técnico relevante.
3. Inspeccionar rama, commits recientes, árbol y estado de trabajo.
4. Contrastar documentación con código y pruebas.
5. Presentar un estado breve antes de cambios materiales.

Al cerrar una sesión o hito:
1. Actualizar documentos afectados según las reglas anteriores.
2. Dejar pendientes y próximo paso explícitos.
3. Confirmar qué se publicó y qué solo quedó local.
4. No suponer que una conversación futura conocerá mensajes no registrados en Git.

La documentación debe permitir que otra persona o asistente retome el trabajo sin depender del historial de chat.


## 8. Regla de avance según resultados de pruebas

- Registrar los resultados significativos de pruebas tanto si son satisfactorios como si no lo son. Un resultado satisfactorio no se deja únicamente en el chat: se incorpora al documento de contexto y, cuando corresponda, al roadmap y al diseño técnico.
- Registrar siempre fecha, componente/commit, plataforma y arquitectura, procedimiento, estado (PASS, FAIL, INCONCLUSIVE o BLOCKED), alcance, limitaciones e incidencias, conforme a la sección 4.
- Si el resultado es FAIL, INCONCLUSIVE o BLOCKED, detener el avance de la tarea o línea de trabajo afectada. Presentar al usuario el hallazgo y preguntarle explícitamente si desea continuar investigando/corrigiendo o dejar el trabajo hasta ese punto.
- No continuar con cambios que dependan del resultado fallido o no concluyente hasta recibir esa decisión. Se pueden realizar únicamente acciones de diagnóstico necesarias para explicar el bloqueo si el usuario autoriza continuar.
- Documentar también la decisión del usuario y el estado en que queda la tarea. No convertir un fallo en PASS por una repetición no equivalente; cada repetición debe conservar su propio alcance y resultado.
- Una prueba PASS solo acredita el alcance ejecutado; no permite marcar como validado un componente o plataforma completa si quedan criterios de aceptación pendientes.
