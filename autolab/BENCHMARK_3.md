# AutoLab 3.0 — protocolo de comparación, etapa 8
Fecha: 2026-12-30. Experimental; no autorización de producción ni gastos adicionales.

## Pregunta
¿El flujo coordinado añade una sobrecarga aceptable o mejora el tiempo integral manteniendo cobertura y seguridad? No comparar modo rápido/selectivo contra integral como si fueran equivalentes.

## Diseño
- Hasta tres pares completos, primer par iniciado hoy; revisar cada par antes de iniciar otro. No lanzar repeticiones ilimitadas ni usar runners de pago. Cada ejecución debe ser push intento 1, nuevo run; no relajar gate ni reusar evidencias de otro run. Para repetir, un comentario de ronda en workflow de rama de ensayo puede disparar nuevo run, revisar equivalencia semántica y diff primero; no tocar pruebas.
- Candidato 162 test_only y previo 161, mismos ZIP/recetas (identidades en PROJECT_STATE.json); mismo código de pruebas original; ocho tareas núcleo en 2.1, las mismas ocho más plan y summary en 3.0. Guard de rama restringido a ensayo; gate no autoriza release/merge. Firma descartable únicamente.
- Ambos ubuntu-24.04, mismos SDK, Java, Node, Gradle, API29/33/35, RAM y política read-only de caché de dependencias previstos. Runners hospedados distintos: comprobar versión de imagen/runner, caché hit/miss, versiones herramientas, tiempos de cola, incidentes externos y otros factores en logs reales. No afirmar control de hardware físico ni caché idéntica. Lanzar pares cercanos, variar orden en rondas siguientes cuando sea posible; si condiciones no coinciden, etiquetar comparación observacional/estratificar. Si falla, registrar causa y no excluir silenciosamente: comparar por separado tasa de éxito, tiempos hasta fallo y costes de recuperación.

## Evidencia y criterios antes de incluir par
Identidad repositorio/commit/rama/run/intento, estado final, lista exacta de jobs, artefactos vigentes y SHA256/CRC, source/recipe/previous/APK dentro de cada run, 52 interacciones, 21 casos arranque, 6 trazas, 24 StorageTest, upgrade sintético e integridad de datos, ensayo ARM32/64, gate negativo y ninguna autorización. Cada run genera APK de ensayo propio, no exigir hash APK idéntico entre runs porque las firmas descartables pueden variar. Registrar si hubo retry HTTP429, conservarlo como factor; no mezclar run normal y recuperado sin etiqueta. Verificar cobertura equivalente y evidencia antes de declarar un par válido. Si CI falla, detener y diagnosticar con límite habitual de correcciones, no corregir código de producto por fallo externo. No iniciar etapa de producción automáticamente.

## Métricas
Wall = updated_at final - run_started_at, también último completed_at - primer started_at (comparar misma definición), cola = run_started_at - created_at; suma de segundos de jobs exitosos y fallidos por separado (no facturación); tiempos de cada job y cadena crítica, sobrecarga plan/summary, proporción Android, tiempos de estabilización si están disponibles, caché, fallos. Para pares válidos, diferencias 3.0-2.1 y porcentaje relativo a 2.1, mediana y rango de diferencias y de cada modo. Tres pares son piloto, no prueba estadística de causalidad ni garantía de ahorro. Reportar resultados aunque 3.0 sea más lento. No bajar cobertura ni tiempos de estabilización sin evidencia separada. Priorizar API33/35 según contribución a cadena crítica, no suma aislada.

## Primer par
- 2.1: autolab/benchmark-21, commit 2daafa58459bcf4bb12bb67322dfa9bfd9fd1fca, run 52790121429, in_progress al consultar.
- 3.0: autolab/benchmark-30, commit 18ae5f952896708cf3584bccc592ddb5ad2cc9ac, run 52790129893, queued al consultar.
La comparación preliminar histórica 1097/1191/1108 s es contexto, no par controlado ni ahorro certificado. Pendiente evidencia final de ambas ejecuciones. No hay agente autónomo; GitHub ejecuta CI nativo independientemente de la conversación.
