# AutoLab 2.0 — plan de nueve etapas
| Etapa | Estado al corte 2026-12-29 | Criterio |
|---|---|---|
| 1 Comunicación bidireccional | Completada | Rama aislada, escritura y relectura, logs y descarga de artefacto |
| 2 Memoria permanente | Completada (validación documental de lectura y diff) | Archivos coherentes, recuperación desde GitHub, main intacta |
| 3 Control de versiones y seguridad | Completada: aislamiento, recuperación y protección de main y baseline verificados | Aislar versiones y verificar recuperación; reglas técnicas de protección sin gastos |
| 4 Transferencia automática | Completada en alcance incremental: reconstrucción cloud y descarga verificados | Validar subida de ZIP completo o flujo fuente, SHA-256, integridad |
| 5 Compilación automática | Completada en alcance de prueba aislada: disparo, build debug, identidad APK y recuperación verificados | Compilación automática desde candidato verificado |
| 6 Laboratorio integral | Completada: build, Android 29/33/35 y Chromium aprobados; evidencias recuperadas | Validación integrada del mismo candidato, métricas diagnósticas |
| 7 Diagnóstico y correcciones | Completada en alcance de diagnóstico reproducible y recuperación sintética acotada | Error controlado, corrección y reintento verificados |
| 8 Calidad y recuperación | Completada en alcance de puerta técnica aislada y recuperación exacta de referencia | Validar evidencia, bloquear fallos, recuperar sin modificar ramas |
| 9 Entrega y panel | Completada en alcance de ciclo sintético integrado; entrega y panel verificados | 8/8 jobs, 16 archivos y 15 hashes, gate del mismo run |
No confundir con plan previo del laboratorio Android de siete etapas: la etapa 3 de interacciones y etapa 4 de rendimiento requieren consolidación. Revisión 165 de ese laboratorio es independiente de AutoLab.

Etapa 4: prueba adicional de transferencia de fuente JS aprobada en GitHub y descarga exacta del candidato experimental. Etapa 5: conectar candidato verificado a compilación debug automática; no publicar ni fusionar en main sin pruebas y autorización.

Etapa 7: diagnosticar señales de jank y tiempos de disponibilidad; validar correcciones limitadas, sin rebajar pruebas. Ver LAB_INTEGRATION.md.

Etapa 8: implementar gate técnico y recuperación con evidencia; mantener bloqueo de errores desconocidos. Ver DIAGNOSIS.md.

Etapa 9: conectar entrega y panel con candidato e informes del mismo ciclo; gate obligatorio en ese flujo y autorización humana para producción. Ver QUALITY_GATE_VALIDATION.md.

Cierre de las nueve etapas experimentales: adaptar el flujo a una mejora real autorizada. No certificar producción ni afirmar autonomía de IA. Ver DELIVERY.md y DASHBOARD.md.

## Complementos de producción autorizados
| Etapa | Estado | Criterio |
|---|---|---|
| 10 Integración con Release | Completada en alcance de ensayo descartable | Gate de referencia limpia y build ARM Release descartable |
| 11 Validación del APK definitivo | Ensayo completado: firma histórica y actualización sintética | Firma del candidato definitivo, ARM físico y actualización histórica real pendientes |
| 12 Entrega automática | Primera entrega firmada verificada | Candidato exacto 161, firma histórica y recuperación aprobadas; validación física y generalización pendientes |
Ver PRODUCTION_BRIDGE.md. El piloto anterior 9/9 sigue completado en su alcance; complementos no equivalen a producción certificada.

Etapa 11 siguiente: firma permanente y actualización segura requieren autorización específica y evidencia. Ver PRODUCTION_BRIDGE.md.

Etapa 12 siguiente: entrega firmada autorizada, validación del candidato exacto y recuperación. Ver UPGRADE_VALIDATION.md.

Etapa 12: PR #1 pendiente de autorización explícita. Ver PRODUCTION_DELIVERY.md.

Primera entrega autorizada completada en run 52644674909. No certificar migraciones reales ni rendimiento. Ver PRODUCTION_DELIVERY.md.

## AutoLab 2.1 — adaptación posterior a la primera entrega
Candidato versionado 162 SOLO ENSAYO: build/Chromium aprobados, Android y actualización en curso (52646166956). Propuesta de promoción reutilizable: 9 pruebas de política simuladas aprobadas (52646711292), no fusionada. Pendiente ciclo completo, preflight integral sin secretos y revisión. Version 161 instalada con éxito según usuario, no certificación de todos los módulos. Ver REUSABLE_PIPELINE.md.

## AutoLab 2.1 — tercer ciclo aprobado
8/8 tareas exitosas, run 52649781162. Candidato 162 de ensayo, no instalar. 52 interacciones, 24 tests de almacenamiento, actualización sintética y APK ARM descartable aprobados. Ocho artefactos recuperados y CRC comprobado, seis trazas y hashes verificados localmente. Producción 161 intacta. Pendiente lock actualizado, preflight reutilizable sin secretos y revisión/autorización de integración. Ver REUSABLE_PIPELINE.md.

## AutoLab 2.1 — promoción ensayada, integración lista
Laboratorio 8/8 y ensayo de promoción 2/2 aprobados. Run 52737987049: 9 unitarias, 10 rechazos con evidencia real, 249 entradas intactas, firma temporal v1/v2. No clave permanente ni APK nuevo instalable. [PR #2](https://github.com/yefferym-bot/Calculadora-Yefferson/pull/2) lista, 12 archivos de infraestructura, 161 intacto, pendiente autorización explícita de merge. No firmar 162. Ver REUSABLE_PIPELINE.md.

## Estado vigente — AutoLab 2.1 integrado (30/12/2026)
PR #2 fusionada con autorización exclusiva de infraestructura. Main 23bfe08f35daa8c3418d868afe9c157db1c15b78 protegido; 12 archivos añadidos, 8 originales intactos; 161 sigue definitivo, 162 ensayo NO INSTALAR. Sin approval.json, sin ejecuciones push observadas para el merge, sin firma permanente. Laboratorio 8/8 y promoción de ensayo 2/2 aprobados. Falta primera mejora funcional autorizada y validación física real. Ver REUSABLE_PIPELINE.md. Este estado sustituye indicaciones históricas de integración pendiente.

## AutoLab 3.0 — etapa 1 aprobada (30/12/2026)
Rama aislada autolab/optimization-3 desde main 23bfe08f35daa8c3418d868afe9c157db1c15b78. Commit 72f4b627037b792a7adbf6809a3801711757dbd4 añade solo cinco archivos de auditoría. Run 52740655822/job 163232781882 completed success; 8/8 pruebas de medición en logs, artefacto 18234879868 recuperado. Metadatos GitHub congelados de cuatro runs. Baseline integral 52649781162: 1097 s wall, 2517 s suma jobs (no facturación), 1617 s Android smoke (64.24%), cadena crítica 1083 s, 2216 s pre-Release. Build119, browser43, API29 434, API33 649, API35 534, upgrade423, gate14, ARM301 segundos. Primer ciclo cancelado 461s (timing inválido excluido), segundo fallido 866s por nombre de artefacto, promoción ensayo 54s. Prioridad: preflight productor/consumidor y clasificación conservadora; recuperación selectiva con identidad comprobada (2.1 aún exige mismo run, intento1); no bajar estabilización API33 ni cobertura sin pruebas. Gradle ya usa cache-read-only; investigar hit/miss. No ahorro demostrado; una sola línea base integral exitosa. Main y candidato 2.1 intactos; 161 definitivo, 162 ensayo no instalar. No se ejecutó build/firma ni infraestructura de pago. Próxima etapa 2 clasificador y preflight; 3 recuperación selectiva; 4 caché/compilación; 5 diagnóstico; 6 conocimiento; 7 modos; 8 comparativa. [Auditoría](https://github.com/yefferym-bot/Calculadora-Yefferson/blob/autolab/optimization-3/autolab/optimization/AUDIT.md). [Run](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52740655822).

## AutoLab 3.0 — etapa 2 aprobada (30/12/2026)
Motor asesor de riesgo y preflight estático en rama autolab/optimization-3, commit final d3aedb6f7e6ca0184e07d4f7d13e5253e7794e42. 5 archivos añadidos respecto a etapa 1. Clasifica diferencias reales entre ZIP reconstruidos, exige receta anterior exacta a producción y versión creciente. Color literal CSS no sensible bajo (retroalimentación rápida), otras modificaciones CSS medio (selectiva), JS/HTML alto, datos/finanzas/inventario/lotes/seguridad/compartido y cambios no soportados crítico. Escala al riesgo máximo, ensayo/version-only integral. No es análisis semántico exhaustivo. No ejecuta recomendaciones ni autoriza producción: ocho tareas obligatorias antes de entrega, gate 2.1 intacto. Preflight valida subconjunto revisado YAML con grafo exacto, matriz APIs, permisos, disparadores, 8 artefactos, 13 conexiones de descarga, referencias literales, duplicados, condiciones y acceso cross-run prohibido; no analiza todo shell dinámico. Reproduce rechazo del error histórico de nombre de artefacto. Primer run 52743193862 falló por duplicación incorrecta de consumidores matrix y omisión de palabra finanzas; corrección matrix 05f21cf48ffc446b3f563e1871ef0e2a9e1ce47d, run 52743255306 solo falla finanzas; corrección vocabulario d3aedb6f7e6ca0184e07d4f7d13e5253e7794e42. Run final 52743335429/job 163241790936 success, 24/24 decisión y 8/8 regresión auditoría según logs; auditoría independiente 52743335399 success. Artefacto 18237596599 descargado. Candidato real 162 reconstruido SHA256 395354b81dfa17cf3d06171533e17a794d1850d33bd62d2a4d49cca0378a8162, riesgo alto, integral, test_only true, autorización/firma false. Main y rama candidata intactos. 161 definitivo, 162 NO INSTALAR. No build, emulador ni firma ejecutados por esta etapa. No ahorro medido ni integración del preflight en flujo operativo aún. Próxima etapa 3 recuperación selectiva segura: primero mismo commit y casos transitorios; no relajar regla intento 1 o combinar evidencias sin protocolo validado. [Pruebas](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52743335429). [Documentación](https://github.com/yefferym-bot/Calculadora-Yefferson/blob/autolab/optimization-3/autolab/optimization/DECISION.md).
