# AutoLab 2.0 — plan de nueve etapas
| Etapa | Estado al corte 2026-12-29 | Criterio |
|---|---|---|
| 1 Comunicación bidireccional | Completada | Rama aislada, escritura y relectura, logs y descarga de artefacto |
| 2 Memoria permanente | Completada (validación documental de lectura y diff) | Archivos coherentes, recuperación desde GitHub, main intacta |
| 3 Control de versiones y seguridad | Completada: aislamiento, recuperación y protección de main y baseline verificados | Aislar versiones y verificar recuperación; reglas técnicas de protección sin gastos |
| 4 Transferencia automática | Completada en alcance incremental: reconstrucción cloud y descarga verificados | Validar subida de ZIP completo o flujo fuente, SHA-256, integridad |
| 5 Compilación automática | En curso: disparo y reconstrucción aprobados; primera ejecución fallida por ruta de seguridad, corrección aplicada | Disparadores autorizados, evitar duplicados, prueba CI |
| 6 Laboratorio integral | Pendiente | Pruebas web, Android 29/33/35, rendimiento, persistencia según cobertura |
| 7 Diagnóstico y correcciones | Pendiente | Error controlado, análisis, corrección y reintento limitado |
| 8 Calidad y recuperación | Pendiente | Gate bloquea fallos, restaura versión estable sin cambios no autorizados |
| 9 Entrega y panel | Pendiente | Ciclo completo, APK/ZIP/informe y panel desde celular |
No confundir con plan previo del laboratorio Android de siete etapas: la etapa 3 de interacciones y etapa 4 de rendimiento requieren consolidación. Revisión 165 de ese laboratorio es independiente de AutoLab.

Etapa 4: prueba adicional de transferencia de fuente JS aprobada en GitHub y descarga exacta del candidato experimental. Etapa 5: conectar candidato verificado a compilación debug automática; no publicar ni fusionar en main sin pruebas y autorización.
