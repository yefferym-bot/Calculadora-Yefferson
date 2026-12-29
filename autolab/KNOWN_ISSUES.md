# Problemas abiertos — no ocultar fallos
## LAB-165-API29-CLEANUP (abierto)
Ejecución 10, run 52588442247, job 162724784990, artefacto 18174031548. En API 29, performance/report.json indica lab_revision 165 y status failed. Sonda Perfetto capturó 715065 bytes; traza principal 55431955 bytes, 16042 paquetes, 120.41 s y estado captured_structural_check. Cleanup falla con Permission denied en rm de /data/misc/perfetto-traces/truchapp-lab-165.pftrace y truchapp-lab-165-probe.pftrace. No es evidencia de fallo de captura. Revisar mecanismo de limpieza autorizado y comportamiento en API 29; mantener puerta de calidad y comprobar nueva ejecución en todas las API. No corregido todavía.
Evidencia: https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52588442247
## AUTOLAB-UPLOAD
Transferencia incremental y descarga del ZIP reconstruido verificadas; subida binaria directa de ZIP grande falló. Ampliación para cambios fuera del alcance actual pendiente si se requiere.
## AUTOLAB-TRIGGER
Workflows originales de compilación y laboratorio siguen con workflow_dispatch; disparo automático de compilación pendiente (etapa 5). El workflow aislado de transferencia sí se disparó con push.
## AUTOLAB-SECURITY
Repositorio público, no subir secretos o datos personales. Protección de main y baseline y recuperación verificadas (etapa 3); no confundir reglas de trabajo con protección aplicada.
## COBERTURA
ARM físico, conectividad local multiusuario, datos reales y recuperación integral no certificados. No declarar producción lista solo por emuladores x86_64.

## AUTOLAB-BRANCH-PROTECTION (cerrado en alcance etapa 3)
Etapa 3: main protected:true tras configuración del usuario. API de detalle devuelve 403. Baseline-165 protected:true tras creación de regla por el usuario; opciones individuales no comprobadas por API. La conexión no escribe configuraciones de protección. Ramas y recuperación verificadas. Ver VERSION_CONTROL.md. No se ha cambiado la visibilidad ni los permisos.

## Etapa 4 — transferencia
Subida directa del ZIP completo por create_blob falló con error de protocolo h2. Rama autolab/transfer-check contiene alternativa de reconstrucción por parche; ejecución 52605091744 exitosa. Validación de un cambio real de código y conexión del candidato a compilación/desarrollo pendientes de etapas posteriores. No afirmar subida binaria completa verificada.

## AUTOLAB-TRANSFER
Flujo incremental verificado en GitHub Actions; subida directa de ZIP grande falló por conexión y no se necesita para cambios existentes de tamaño admitido. Añadir/eliminar/renombrar entradas y cambios grandes requieren ampliar y probar el método. Consultar TRANSFER.md. El resultado Android de ejecución 10 no cambia.

Actualización etapa 4: transferencia sintética de código real JS aprobada localmente y en GitHub Actions (run 52606463932), candidato publicado como artefacto temporal y recuperado byte a byte. Sigue pendiente integrar el candidato a compilación y publicación persistente en desarrollo (etapa 5), probar mejoras reales y soportar altas/bajas o archivos grandes según necesidad. No se ha validado subida directa de ZIP completo.

## AutoLab etapa 5
Primera ejecución automática 52607359052: prepare.py rechazó directorio temporal incorrecto. Corrección de ruta aplicada en c9da04d13a3dba17300d78bc21eeb93e5e3fbcc2, sin desactivar la protección. Revalidación exitosa en run 52607610203. APK debug recuperado y verificado byte a byte contra el reporte y el JS candidato. Problema de ruta cerrado.

## Pendientes tras etapa 5
Compilación automática aislada aprobada. Pendientes: prueba de cancelación de ejecuciones concurrentes, integración del mismo candidato al laboratorio Android/web (etapa 6), publicación persistente y entrega controlada (etapas posteriores), compatibilidad ARM y pruebas en teléfono real. El APK x86_64 debug es exclusivamente experimental; no se aprobó una versión de producción. Firma apksigner v1/v2 verificada en CI con advertencias META-INF.

## Etapa 6 en curso
LAB-165-API29-CLEANUP: corrección experimental implementada y pruebas simuladas aprobadas; falta confirmar en API 29 real. Run integrado 52609551627 en curso. No marcar resuelto hasta comprobar captura, limpieza, retorno a permisos normales y resultado CI. Persistencia prolongada, ARM físico, conectividad local y publicación persistente siguen pendientes.

## Actualización LAB-165-API29-CLEANUP
Resuelto en el harness aislado de etapa 6 (run 52609551627, API 29 success, cleanup=emulator_root_then_unroot). ZIP original no modificado: aún falta integración permanente autorizada de la corrección. No declarar resuelto en workflow original.
## LAB-165-JANK-DIAGNOSTIC (abierto)
Muestras debug x86_64: API 29 54/55, API 33 15/28, API 35 9/40 fotogramas janky; investigar metodología y trazas antes de atribuir causas o fijar umbrales. Tiempos de disponibilidad también requieren análisis. No es fallo del workflow, no es certificación de rendimiento. Ver LAB_INTEGRATION.md.

## Actualización etapa 7
LAB-165-JANK-DIAGNOSTIC sigue abierto: diagnóstico de informes reproducible, p95 53/150/150 ms, legacy jank separado, ready incluye comprobaciones posteriores al lanzamiento. No causa demostrada ni mejora de rendimiento aplicada; falta análisis semántico de trazas y repetición comparable. Recuperación automática demostrada exclusivamente con fixture sintético, no errores arbitrarios; clasificación de fallos reales adicionales y gate técnico pendientes.

## Actualización etapa 8
Puerta técnica de calidad validada en rama aislada con evidencia fijada (run 52614172542). Falta integrarla al flujo de nuevos candidatos/entrega y establecer controles de producción autorizados. No se ha configurado como check obligatorio de main; producción permanece bloqueada por política y por falta de certificación ARM, conectividad, datos y diagnóstico de rendimiento. Referencia recuperada exactamente, no declarada versión estable certificada.

## Pendientes posteriores a las nueve etapas experimentales
Ciclo sintético 52615643614 aprobado, pero generalización a cambios de producto, integración persistente de corrección Perfetto, investigación de jank, pruebas físicas ARM, multiusuario, integridad/recuperación de datos y autorización de producción pendientes. El gate no es check obligatorio de main. Artefactos de entrega caducan a 7 días; el panel documental es persistente, no un servicio de actualización autónomo.
