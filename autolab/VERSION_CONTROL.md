# Control de versiones y seguridad — etapa 3
Fecha de corte: 2026-12-29. Estado: aislamiento y recuperación verificados; main y baseline protegidas.
## Ramas
- main: rama principal, no escribir ni fusionar sin autorización expresa.
- autolab/baseline-165: referencia conservada, no escribir. No certificada por CI: API 29 pendiente.
- autolab/development: base para desarrollo; cada tarea en rama aislada desde versión autorizada y verificada. Antes de integrar, revisar diff y pruebas.
- autolab/recovery-check: solo experimentos de recuperación, nunca producción.
- autolab/project-memory: documentación y estado, independiente del APK.
- autolab/connection-check: evidencia de etapa 1.
## Evidencia
Base: 19c412c82c21fd99b54f2eb0749eca40a18f076c. ZIP blob: 2eb31b3dbb357b0b285410e474d3e0b0da845c8a. Workflow laboratorio blob: 213bde627b4e990a6408b54617bdbc7478c4e3d9. Workflow compilación blob: c8709822d626143d9596a38231c5904e5869d590.
Cambio sintético añadido en recovery-check: cacb430db46e7cbf02340f3d9722d19330199415; reversión: c8f34387dbb9c87f9189c61b2a7106838b7c3e6d. Árbol Git de base y reversión: ee34d9ac0128ed60c98e6898da9b3141cda9aec5. Diff final vacío; main, baseline y development idénticos a base al comprobarlos. Prueba de recuperación documental, no recuperación de datos de granja ni de APK instalado.
## Protección técnica
Inicialmente main no estaba protegida. El usuario creó una regla clásica el 2026-12-29. GET /branches/main confirma protected:true y commit original intacto. Captura del formulario confirma PR requerido, bypass desactivado, force push y eliminación desactivados; detalle de protección API responde 403, por lo que no se verificó cada ajuste por API. El usuario creó además una regla clásica para autolab/baseline-165. GET /branches?per_page=100 confirma protected:true para main y baseline-165, ambas en el commit original. La captura muestra la regla creada y aplicada a una rama. No se han comprobado individualmente las opciones de bloqueo de baseline mediante API.
En https://github.com/yefferym-bot/Calculadora-Yefferson/settings/branches crear regla clásica para main: Require a pull request before merging; no permitir force pushes ni eliminación; Do not allow bypassing the above settings. Si solo hay un titular, no exigir una aprobación independiente hasta disponer de revisor distinto; mantener aprobación humana explícita como procedimiento y no fusionar por cuenta propia. No exigir status checks que aún no se disparan automáticamente; configurar en etapas 5/8. Proteger además baseline-165 contra cambios y borrado (regla específica, lock branch si se desea preservar inmutable). Verificar configuración por lectura y no intentar cambios de prueba en main.
Documentación: https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/managing-a-branch-protection-rule
## Recuperación y límites
Recuperar por commit exacto y rama nueva; comparar árbol/huella, revisar CI antes de considerar candidato para main. No force-push. Mantener copia independiente si se necesita resiliencia frente a pérdida del repositorio. No subir secretos, claves, datos productivos; no cambiar firma ni visibilidad. No gasto adicional autorizado. Protección de ambas ramas confirmada; quality gate aún no automatizado.
