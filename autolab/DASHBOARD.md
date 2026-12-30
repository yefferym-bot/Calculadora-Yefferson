# TruchApp AutoLab 2.0 — Panel de control

**Corte verificado: 29 de diciembre de 2026.** Este panel es un índice persistente de GitHub; el estado en tiempo real se consulta en las ejecuciones de Actions. Los archivos de evidencia de Actions caducan.

## Estado actual
- 9 de 9 etapas demostradas en sus alcances experimentales. Ciclo final 8/8 trabajos aprobados y paquete verificado. No equivale a certificación de producción.
- Android versionCode 161 · versionName 4.16.99 · laboratorio rev.165. Sin nueva versión de producción.
- Ramas main y autolab/baseline-165 protegidas, conservan el commit 19c412c82c21fd99b54f2eb0749eca40a18f076c.
- Infraestructura adicional contratada: S/0.00.
- No instalar APK debug x86_64. Producción y fusión automática bloqueadas.

## Consultar desde el celular
| Área | Estado registrado | Abrir |
|---|---|---|
| Flujo completo de entrega | Aprobado: 8/8 trabajos, paquete verificado | [Ejecución 52615643614](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52615643614) |
| Compilación aislada etapa 5 | Aprobada | [Ejecución 52607610203](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52607610203) |
| Laboratorio integral etapa 6 | 4 entornos aprobados | [Ejecución 52609551627](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52609551627) |
| Diagnóstico etapa 7 | Aprobado en prueba controlada | [Ejecución 52612957059](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52612957059) |
| Quality Gate etapa 8 | 11 casos negativos rechazados | [Ejecución 52614172542](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52614172542) |

[Historial de Actions](https://github.com/yefferym-bot/Calculadora-Yefferson/actions) · [Workflow de entrega](https://github.com/yefferym-bot/Calculadora-Yefferson/blob/autolab/delivery-check/.github/workflows/autolab-delivery.yml) · [Estado del proyecto](PROJECT_STATE.json) · [Pendientes](KNOWN_ISSUES.md) · [Reglas](DEVELOPMENT_RULES.md)

## Cómo recuperar resultados
En la ejecución integral, consultar el resumen de trabajos. Si delivery y status-panel aprueban, abrir Artifacts y descargar AutoLab-ENTREGA-LAB-NO-INSTALAR. Incluye APK debug y ZIP candidato, panel.html, informes JSON, gradle.log, SHA256SUMS.txt. Retención 7 días desde su generación. Descomprimir en una carpeta y abrir panel.html. Si no hay aprobación, no usar artefactos intermedios como entrega validada. Si el artefacto expira, se necesita una nueva ejecución; este panel no almacena binarios ni refresca automáticamente el estado documental.

## Límites
El flujo actual autoriza solo el candidato sintético de laboratorio fijado por SHA-256; no habilita todavía cualquier modificación de producto. Rendimiento, ARM físico, conectividad multiusuario, recuperación de datos reales y producción no certificados. El asistente razona durante una interacción activa; GitHub ejecuta reglas y pruebas independientemente. No se fusiona ni firma una versión real sin autorización humana.

## Última entrega verificada
[Artefacto final 18186221628](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52615643614/artifacts/18186221628): 16 archivos, 15 huellas verificadas, 4 entornos y 52 interacciones aprobadas. Retención 7 días. Producción bloqueada. Diagnóstico de fluidez pendiente. Para nuevas tareas, utilizar START_HERE.md y validar una modificación real autorizada antes de generalizar el flujo.

## Complementos para APK instalable
Etapa 10 en curso: [ensayo Release ARM con referencia limpia](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52619974083). Firma descartable, NO-INSTALAR. Etapas 11 y 12 pendientes. [Plan de producción](PRODUCTION_BRIDGE.md). Las nueve etapas del piloto no significan una versión definitiva firmada.

Ensayo etapa 10: compilación debug de referencia limpia aprobada y artefacto verificado; laboratorio en curso al consultar. Release ARM descartable pendiente de gate.

Etapa 10 aprobada: [ejecución 52619974083](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52619974083), 7/7 jobs. [Artefacto Release de ensayo NO-INSTALAR](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52619974083/artifacts/18187588160). Etapa 11 pendiente; no es APK definitivo.

Etapa 11: [validación de firma y actualización](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52641239784). Certificado histórico de versiones 157 y 158 verificado; almacenamiento y actualización sintética en ejecución. Producción no autorizada. Ver UPGRADE_VALIDATION.md.

Etapa 11: 24/24 pruebas de almacenamiento aprobadas, firma histórica aprobada; prueba de actualización detenida por formato de salida de instrumentación. Corrección 1/3 en [nuevo run 52642302141](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52642302141), pendiente de resultado.

Etapa 11: [reintento aprobado 52642302141](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52642302141), 2/2 jobs, 24/24 almacenamiento, actualización 160→161 sintética con snapshot intacto y rechazo de firma distinta. Pendientes firma definitiva y validación física. Etapa 12 siguiente.

Etapa 12: [ensayo de firma aprobado](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52644020341). 249 entradas de contenido idénticas, 6 controles negativos rechazados. [PR #1 para revisión del propietario](https://github.com/yefferym-bot/Calculadora-Yefferson/pull/1); firma permanente pendiente. No instalar ensayo.

## Primera entrega definitiva firmada
[Run 52644674909](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52644674909) aprobado. [TruchApp 161 / 4.16.99 firmado](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52644674909/artifacts/18196981063). Firma histórica y contenido comprobados. Retención 7 días. Validación física y adaptación a futuras mejoras pendientes. Las doce etapas se han demostrado para este candidato, en sus respectivos alcances.

## AutoLab 2.1
Usuario confirma instalación exitosa de 161 en teléfono y acceso al lote. [Candidato versionado 162 de ensayo](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52646166956): build y Chromium aprobados, otros jobs en curso al consultar. [Pruebas de política de promoción](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52646711292): 9/9 simuladas, sin firma. [Detalle](REUSABLE_PIPELINE.md). 162 no instalar; no nueva entrega firmada.

AutoLab 2.1: API33 falló por muerte del proveedor externo de fuentes; ajuste de ventana estable en harness, 1/3 correcciones. [Nuevo ciclo 52647304376](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52647304376). 161 no modificado. Propuesta de promoción requiere actualizar lock tras verificar nuevo ciclo.

AutoLab 2.1: segundo ciclo 52647304376, 7/8 jobs aprobados, API33 recuperado, almacenamiento 24/24 y actualización sintética 161→162 aprobados. Release bloqueado por nombre incorrecto de artefacto. Corrección 2/3 aplicada, [tercer ciclo 52649781162](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52649781162). No instalar 162.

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
