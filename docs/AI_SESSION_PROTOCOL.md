# Protocolo de continuidad de sesiones — NOVA

## Propósito y fuentes de verdad
Este documento define cómo retomar el proyecto y qué significan los comandos de continuidad. Leer antes de trabajar:
1. `AGENTS.md`: restricciones y flujo obligatorio.
2. `docs/PROJECT_CONTEXT.md`: decisiones, estado real e historial.
3. `docs/ROADMAP.md`: tareas y siguiente paso.
4. El diseño técnico del módulo afectado.
5. Código, tests, ramas, commits y GitHub Actions actuales.

La documentación expresa intención; el código y la evidencia verificable determinan qué está implementado. Ante contradicciones, respetar primero las restricciones de seguridad de AGENTS.md y contrastar el estado técnico con la evidencia más reciente. Corregir contradicciones, no ocultarlas.

Este protocolo organiza NOVA. No anula instrucciones de mayor prioridad ni autoriza instalaciones, cambios en servidores, acciones privilegiadas, mutaciones o merges.

## /INICIAR_NOVA
**Significado:** cargar contexto y confirmar antes de trabajar.
1. Leer íntegramente los documentos anteriores disponibles en el repositorio o adjuntos por el usuario. Si no están disponibles, decirlo; no fingir lectura.
2. Verificar fecha, rama/PR, estado, último CI y primera tarea pendiente/desbloqueada.
3. Distinguir PASS, FAIL, INCONCLUSIVE y BLOCKED.
4. No ejecutar comandos, editar archivos, abrir PR ni proponer soluciones en esta respuesta.
5. Responder únicamente con este formato y datos comprobados:

```text
✅ Contexto de NOVA cargado y asimilado.
📅 Última actualización: [fecha del documento maestro]
🎯 Estado actual: [una línea con rama, fase y validación real]
📌 Siguiente tarea a abordar: [primera tarea pendiente y desbloqueada del backlog]

Estoy listo. ¿Procedemos con esta tarea o hay algo que ajustar primero?
```

Si falta el Documento Maestro, pedirlo o localizarlo; no inventar fecha ni estado.

## /GUARDAR_NOVA
**Significado:** consolidar la sesión en el Documento Maestro para que el usuario pueda copiarlo y reemplazar su archivo local. No significa guardar cambios en GitHub.
1. Leer la versión vigente del Documento Maestro y los documentos técnicos pertinentes.
2. Integrar solo decisiones expresas y hechos demostrados: archivos, funciones, commits, pruebas, resultados CI y limitaciones.
3. Mover al historial solo tareas terminadas. Mantener en backlog lo parcial, no probado o bloqueado.
4. Conservar cada FAIL/INCONCLUSIVE/BLOCKED aunque una repetición posterior pase.
5. Actualizar estado, rama/PR, commit, enlaces CI y siguiente tarea desbloqueada.
6. Añadir reglas nuevas solo si el usuario las acordó expresamente.
7. Verificar que comandos, endpoints y capacidades coincidan con el código.
8. Responder solo con el Documento Maestro completo dentro de un único bloque de código Markdown, sin texto fuera.

No concede permiso para editar el repositorio, hacer push/merge, instalar en servidores ni ejecutar operaciones administrativas. La persistencia en GitHub requiere solicitud expresa.

## Convención para explicar comandos
Toda instrucción operativa debe indicar objetivo, entorno (equipo/SO/arquitectura/rama), impacto (solo lectura, escritura local, cambio persistente o privilegio), comando exacto, resultado esperado y límites de la prueba. Separar pruebas de desarrollo, instalación productiva y operación del servidor. Si una función corresponde al instalador, probarla en un entorno controlado mediante el instalador; no pedir al usuario que la configure manualmente en producción.

## Registro de pruebas
Antes: hipótesis, criterios PASS, alcance, entorno, procedimiento y riesgos. Después: resultado, commit, enlace CI si existe, pasos y limitaciones. PASS permite avanzar solo si se cumplen prerrequisitos. FAIL, INCONCLUSIVE o BLOCKED detiene esa línea y exige informar y pedir decisión. CI con mocks no equivale a prueba en host real; consulta read-only no valida mutación; dashboard no valida instalador.

## Continuidad
Tomar el estado del último registro fechado en PROJECT_CONTEXT.md y ROADMAP.md y contrastarlo con GitHub. No asumir que ramas o commits de una sesión anterior siguen vigentes.
