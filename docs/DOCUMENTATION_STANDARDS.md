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


## 8. Puerta obligatoria de pruebas y autorización para continuar

Esta regla es obligatoria para asistentes, desarrolladores y CI cuando una prueba determine el siguiente paso del proyecto. No es una recomendación opcional.

### 8.1 Antes de ejecutar

Antes de una prueba significativa, comunicar o registrar:
1. Hipótesis/requisito que se desea comprobar.
2. Criterio de aceptación observable (qué evidencia exacta cuenta como PASS).
3. Plataforma, versión, arquitectura y condiciones relevantes.
4. Procedimiento/comando reproducible y alcance.
5. Resultado esperado y riesgos/efectos secundarios.

No ampliar el alcance de una prueba después de ejecutarla para declarar cubiertos criterios que no se probaron.

### 8.2 Decisión posterior obligatoria

| Resultado | Acción obligatoria |
|---|---|
| PASS | Registrar evidencia, alcance y limitaciones. Actualizar contexto/roadmap/diseño según corresponda. Continuar con el siguiente paso planificado si sus demás prerrequisitos están satisfechos. |
| FAIL | Registrar error y evidencia. Detener inmediatamente la línea afectada y preguntar al usuario si desea continuar investigando/corrigiendo o dejar el trabajo hasta ese punto. |
| INCONCLUSIVE | Registrar qué impidió concluir. Detener la línea afectada y preguntar al usuario si desea continuar o dejarla hasta ese punto. |
| BLOCKED | Registrar la condición bloqueante. No sustituirla por una prueba no equivalente ni avanzar con trabajo dependiente. Preguntar al usuario cómo proceder. |

### 8.3 Reglas de continuidad

- Ante FAIL, INCONCLUSIVE o BLOCKED, no ejecutar más pruebas de esa línea ni implementar cambios dependientes hasta que el usuario autorice continuar. Se permite completar la documentación del resultado y explicar la pregunta de decisión.
- Si el usuario autoriza continuar, el siguiente paso debe ser diagnóstico o corrección dirigido al fallo; definir nuevos criterios de aceptación antes de repetir la prueba.
- Cada repetición constituye un registro independiente. Conservar el historial de intentos fallidos aunque una prueba posterior resulte PASS.
- Registrar la decisión del usuario (continuar/dejar en pausa) y el estado resultante.
- Un PASS acredita únicamente el criterio, commit, plataforma y alcance probados; no certifica automáticamente el producto completo ni otras arquitecturas.
- Los comandos rutinarios de lectura que no evalúan un requisito ni cambian una decisión no necesitan registro individual. Los resultados de pruebas significativas sí se registran siempre, sean satisfactorios o no.


## 9. Pruebas en caliente sobre un servidor funcional

Cuando no exista VM y se utilice un host que presta servicios reales:
- Tratarlo como producción, no como entorno desechable. Diseñar primero el alcance y las salvaguardas.
- Separar preparación/build externo, inventario de solo lectura, simulación de cambios, instalación, arranque, validación y reversión en fases distintas.
- Obtener autorización explícita para cada fase que requiera privilegios o modifique estado; la aprobación del plan no equivale a autorización para ejecutar.
- Prohibir actualizaciones generales, reinicios del host y cambios en servicios, contenedores, red, firewall o datos ajenos al producto probado.
- Revisar simulación APT antes de instalar; cancelar si propone cambios no aprobados fuera del alcance.
- Establecer criterio de reversión y acceso administrativo independiente antes de la primera modificación.
- La prueba debe empezar con la menor exposición de red posible (loopback) y no validar acceso remoto hasta una revisión separada.
- Comparar el estado de servicios y conectividad antes/después; registrar evidencia sanitizada y no almacenar secretos ni detalles privados del host.
- Detener la línea ante cualquier efecto colateral o resultado FAIL/INCONCLUSIVE/BLOCKED y solicitar decisión al usuario.
