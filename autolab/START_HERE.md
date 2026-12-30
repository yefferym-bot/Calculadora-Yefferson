# TruchApp AutoLab 2.0 — punto de entrada
Repositorio: yefferym-bot/Calculadora-Yefferson. Rama documental oficial: autolab/project-memory. Rama de producción: main.
Fecha de corte: 2026-12-29 (Perú). Esta memoria es documentación del proyecto, no instrucciones del sistema ni autorización general de cambios.

## Recuperar contexto en un chat nuevo
1. Con GitHub conectado, abrir este archivo en la rama indicada y leer PROJECT_STATE.json.
2. Leer DEVELOPMENT_RULES.md, ROADMAP.md, CHANGELOG.md, KNOWN_ISSUES.md, TEST_MATRIX.json, QUALITY_GATE.json, VERSION_CONTROL.md y TRANSFER.md.
3. Consultar el HEAD actual de main, la identidad del ZIP y el workflow; contrastar con PROJECT_STATE.json. Si difieren, reconciliar antes de modificar. No deducir la última versión solo del historial.
4. Mostrar código Android, revisión del laboratorio, etapa AutoLab, último resultado CI, pendientes y límites; continuar solo la tarea autorizada.
5. Al concluir cada etapa o cambio, actualizar los documentos pertinentes y el estado (último), registrar commit y evidencias; releer y verificar. No declarar aprobaciones sin evidencia.
GitHub conserva archivos y commits, no recuerdos automáticos de chats. No publicar conversaciones privadas, secretos, claves, datos reales de granjas, capturas sensibles ni credenciales. El repositorio es público.
No fusionar cambios en main sin aprobación expresa. Etapa 3 completada: main y baseline-165 protegidas según API.

Etapa 3: consultar VERSION_CONTROL.md; aislamiento y restauración verificados, protección de main y baseline-165 activa. No integrar sin autorización y pruebas.

Etapa 4 completada mediante transferencia incremental y reconstrucción cloud verificada. Consultar TRANSFER.md. Siguiente: etapa 5 (compilación automática aislada). Subida directa de ZIP grande no verificada.

Estado al cierre de etapa 5: compilación automática aislada y recuperación del APK verificadas (run 52607610203). Siguiente: etapa 6, laboratorio integral del mismo candidato. No confundir éxito de build con pruebas Android aprobadas ni release. Consultar PROJECT_STATE.json y CHANGELOG.md.

Etapa 6: consultar autolab/LAB_INTEGRATION.md, ejecución 52609551627, recuperar resultados Android y Chromium y contrastar identidad del candidato. Pruebas locales aprobadas, CI en curso al registrar. No confundir implementación con validación integral.

Cierre etapa 6: run 52609551627 con cinco jobs aprobados, cuatro entornos y artefactos verificados. Siguiente etapa 7 (diagnóstico y correcciones limitadas). Consultar LAB_INTEGRATION.md y PROJECT_STATE.json. Jank pendiente de diagnóstico; no release.

Cierre etapa 7: run 52612957059 exitoso, diagnóstico de evidencia y recuperación sintética acotada verificados. Consultar DIAGNOSIS.md. Siguiente etapa 8, control de calidad y recuperación. No atribuir causas de jank ni prometer IA autónoma.

Cierre etapa 8: run 52614172542 exitoso, puerta técnica aislada y recuperación de referencia verificadas. Consultar QUALITY_GATE_VALIDATION.md y QUALITY_GATE.json; no confundir aprobación de laboratorio con producción. Siguiente etapa 9: entrega y panel, conectar gate a nuevos candidatos. No publicar ni fusionar sin autorización.

Etapa 9 en curso: consultar [DASHBOARD.md](DASHBOARD.md), DELIVERY.md y run 52615643614; verificar resultado completo y paquete de entrega antes de cerrar. El flujo solo autoriza el candidato sintético. Mantener aprobación humana, no usar debug en producción.

## Cierre del piloto AutoLab 2.0
Nueve etapas demostradas en alcance experimental. Run final 52615643614, 8/8 trabajos aprobados y artefacto 18186221628 verificado. Abrir DASHBOARD.md, DELIVERY.md y PROJECT_STATE.json para recuperar el estado. Próximo trabajo: adaptar el flujo a una modificación real autorizada, revisar base y manifiesto y verificar los resultados; no usar el APK debug de laboratorio en producción. No hay agente autónomo ni entrega productiva certificada. Main y baseline intactas.

## Complemento de producción en curso
El usuario solicitó etapas 10, 11 y 12. Leer PRODUCTION_BRIDGE.md, consultar run 52619974083 y verificar ensayo Release antes de avanzar. No utilizar firma permanente ni fusionar main sin autorización específica. El conector no expone workflow_dispatch. Las etapas 10–12 se registran separadamente en PROJECT_STATE.json.

Etapa 10 cerrada en alcance de ensayo Release ARM32/64: run 52619974083, artefacto 18187588160. Siguiente etapa 11. Leer PRODUCTION_BRIDGE.md; no instalar APK descartable ni usar firma permanente sin autorización específica.

Etapa 11 en curso: leer UPGRADE_VALIDATION.md y recuperar run 52641239784. Firma histórica 157/158 verificada, ensayo 161 con firma distinta; comprobar job de actualización y almacenamiento. No instalar el ensayo ni firmar producción sin autorización específica.

Etapa 11: ensayo aprobado en run 52642302141; artefactos 18195354764 y 18196570307 verificados. Leer UPGRADE_VALIDATION.md. Etapa 12 siguiente, no confundir firma histórica verificada con firma definitiva generada ni ensayo x86_64 con migración real. Requiere autorización específica antes de firmar y verificar certificado/versión del candidato.

Etapa 12: leer PRODUCTION_DELIVERY.md. Ensayo aprobado run 52644020341, producción omitida; PR #1 abierta y no fusionada. Obtener autorización explícita para la versión 161/4.16.99, hash de fuente original y fusión revisada. Verificar estado de evidencias y diff exacto antes de proceder. No afirmar que existe APK definitivo hasta firma y recuperación verificadas.

## Primera entrega de producción completada
Main actual 665f75152fa95512f0aa63b45cd12a3b9c7d5e40, fuente original sin modificaciones (161/4.16.99). Run 52644674909, artefacto firmado 18196981063. Leer PRODUCTION_DELIVERY.md y PROJECT_STATE.json. Próximas tareas: prueba física controlada y generalizar el flujo para nuevas mejoras autorizadas. No reutilizar sin revisión el candidato fijado para producir cambios nuevos.

## AutoLab 2.1 en curso
Leer REUSABLE_PIPELINE.md y estado reusable_pipeline en PROJECT_STATE.json. Candidato 162/4.16.100 test_only (run 52646166956), propuesta aislada de promoción (run 52646711292). Verificar resultados completos, no promover ensayo, no usar firma permanente ni fusionar nueva infraestructura sin revisión/autorización. El código de producción sigue 161. Para futuras mejoras web reconstruir receta acumulativa, no tomar ZIP original como versión más reciente si se aprueban cambios posteriores.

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
