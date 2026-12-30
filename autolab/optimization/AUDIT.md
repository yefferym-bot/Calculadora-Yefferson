# AutoLab 3.0 — etapa 1: auditoría (30/12/2026)

## Alcance
Rama aislada autolab/optimization-3 desde main 23bfe08f35daa8c3418d868afe9c157db1c15b78. No tocar ZIP, recetas, firma, ramas operativas ni reglas de producción. Esta etapa mide y diagnostica; no acelera todavía las pruebas. Sin infraestructura de pago.

## Mediciones observadas
Fuente: API GitHub Actions, run [52649781162](https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52649781162), commit aa1992cb3544579b78b74d7ea16f5d5cd05824c9, 8/8 jobs. Metadatos congelados en baseline-metadata.json. Wall: 1097 s (18m17s). Suma de duración jobs: 2517 s (41m57s); no son minutos facturados. Tres Android smoke: 1617 s (64.24% de suma). Cadena de dependencias: 1083 s (18m03s); diferencia 14 s, no adjudicar exclusivamente a cola.

| Job | Segundos |
|---|---:|
| Build | 119 |
| Chromium | 43 |
| Android29 | 434 |
| Android33 | 649 |
| Android35 | 534 |
| Upgrade/storage | 423 |
| Gate | 14 |
| ARM rehearsal | 301 |

Ciclos previos: 52646166956 cancelado (461 s; un timestamp negativo, excluido del total parcial); API33 proveedor externo murió. 52647304376 falló (866 s; 7/8 jobs aprobados; nombre de artefacto incorrecto). Tercer ciclo exitoso 1097 s. Ensayo de promoción 52737987049 54 s, dos jobs correctos, no comparable con laboratorio integral. Los dos ciclos exitosos de distintos tipos no son una muestra estadística suficiente.

## Hallazgos y prioridades
- P0: preflight estático de nombres productor/consumidor de artefactos, DAG, rutas y recetas antes de costosos builds. El nombre mal escrito hizo repetir un ciclo entero. Mantener control de calidad fail-closed.
- P1: clasificación conservadora de cambios con escalamiento por dependencia y riesgo. Modo rápido/selectivo solo feedback, nunca autorización de firma.
- P1: reintento de jobs fallidos en el mismo commit cuando corresponda; actual gate/promoción exige intento 1 y evidencia del mismo run. No cambiar esta condición hasta validar protocolo de identidad y procedencia. Cambios de workflow requieren nuevo commit. Reutilización cross-run solo tras pruebas negativas y revisión; 2216 s de trabajos pre-Release en el baseline son exposición teórica a repetición, no ahorro medido.
- P2: investigar caché Gradle: ya usa setup-gradle con cache-read-only:true; no asumir cache hit/miss sin logs. Playwright instalación 20s aprox, interacción 13s; baja prioridad frente a Android. No cachear firmas, datos de prueba, APK sin identidad, resultados de gate.
- P2: API33 domina camino crítico; estabilización 120 s validada, no reducir sin experimentos repetidos. Tres emuladores ya paralelos; release gate espera todos. Upgrade usa dos fixtures y almacenamiento; evitar duplicación solo si conserva identidad y prueba de actualización real en emulador.
- P3: clasificar causas y registrar casos de aprendizaje. Evidencia de rendimiento debug no certifica fluidez en ARM físico.

## Próximas etapas
2. Clasificador de riesgo + preflight, con pruebas negativas. 3. Recuperación selectiva. 4. Caché/compilación. 5. Diagnóstico. 6. Base de conocimiento. 7. Modos de flujo. 8. Comparativa con múltiples corridas bajo condiciones equivalentes. Métricas: wall, suma de segundos de jobs, reintentos, tareas repetidas, tasa de fallos, cobertura, integridad y datos. No prometer porcentaje de ahorro. Gate y firma de 2.1 siguen intactos.
