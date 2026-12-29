# Reglas de trabajo
- Objetivo: desarrollar TruchApp desde celular, sin contratar infraestructura ni API de IA; usar herramientas y runners estándar gratuitos cuando sean aplicables. Verificar cuotas y no habilitar gastos.
- Usuario decide diseño, funciones, aprobación final; asistente analiza y prepara modificaciones, pruebas y documentación. Diseños importantes: muestra visual y aprobación antes de integrar.
- Identificar siempre base por commit y huella del ZIP; separar versionCode/versionName Android, revisión del laboratorio y etapa AutoLab. No subir una versión antigua ni aumentar versionCode por documentación.
- Trabajar en rama aislada; conservar main, firma del APK, datos, migraciones, módulos ajenos y workflow build-from-zip.yml salvo autorización específica. No force-push ni merges automáticos; main y baseline protegidas.
- Probar cada etapa antes de avanzar; comparar cambios y resultados. No eliminar funciones, rebajar pruebas ni maquillar errores. Máximo tres intentos de corrección por ciclo; detener y diagnosticar si persiste.
- Utilizar datos sintéticos y APK debug aislado, nunca datos productivos ni instalación debug sobre granja real. Mantener credenciales fuera de repositorio/logs; no volcar secretos ni datos personales.
- Conservar entregables: APK de producción solo por build firmado autorizado, ZIP fuente si corresponde, evidencia y resultado. Los artefactos debug NO-INSTALAR no son APK de entrega.
- Chat temporal: razonamiento y correcciones solo durante interacciones activas; CI puede ejecutar pruebas independientemente. No prometer agente autónomo ni trabajo en segundo plano.
- Actualizar memoria documental después de cada avance verificado, anotando decisiones, límites y pendientes. Un error CI no se transforma en éxito por actualizar documentación.

- Consultar VERSION_CONTROL.md antes de cualquier cambio. Baseline-165 es referencia no certificada; development es base para candidatos; recovery-check solo para pruebas. Protección de main activa; no escribir directamente en ella. Baseline protegida; no escribir en ella. Recuperar por commit y verificar árbol/huellas, no force-push.

- Preferir transferencia incremental (TRANSFER.md) cuando los cambios sean reemplazos de entradas existentes; revisar manifiesto, hashes y alcance. Reconstruir en rama aislada, comparar contenidos y no usar artefactos de prueba como versión estable. No asumir que la subida directa de ZIP grande está habilitada.
