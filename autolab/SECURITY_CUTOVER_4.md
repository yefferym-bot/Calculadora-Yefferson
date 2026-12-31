# AutoLab 4.0 — plan de migración protegida de firma
Fecha: 2026-12-31. Estado: diseño revisado documentalmente, no ejecutable ni activado.
Base de producción verificada: main d637bac39de881e8ca30e08c0ea083520c08bc3b; código 164/4.16.102.
No contiene valores de secretos, tokens ni código de extracción. No es autorización de firma, transferencia, borrado o fusión.

## Auditoría de rutas existentes
Árbol main no truncado: seis archivos YAML en .github/workflows. Tres contienen referencias directas a los cuatro secretos de firma y ninguno declara environment:
- autolab-production-delivery.yml, blob a0d5237572486f405c4f46b1a95df7500737810c: ruta histórica exacta 161, push main o rama histórica, job de firma condicionado a main; cambiar el propio YAML coincide con su filtro de paths y podría disparar la ruta histórica. No modificar ni reactivar sin deshabilitar primero su ejecución de producción de forma controlada.
- autolab-promote-approved.yml, blob 619641e418e3fbd02346acdb4d6672a4505542aa: promoción vigente, push main al cambiar approval.json; firma condicionada a main. Preservar hasta transición autorizada, no tocar approval.json durante migración.
- build-from-zip.yml, blob c8709822d626143d9596a38231c5904e5869d590: manual, sin restricción de rama en job, compila código y usa secretos. Debe retirarse como ruta de firma o reemplazarse por build sin secretos. No ejecutar con candidato 4.0.
- autolab-promotion-3-review.yml, autolab-promotion-selftest.yml, truchapp-test-lab.yml: sin referencias directas detectadas a los cuatro nombres. Auditoría de referencias estáticas, no demostración de ausencia de accesos dinámicos en todos los refs/Apps.
Main requiere PR, sin bypass, fuerza ni eliminación (evidencia visual del propietario). No exige revisiones ni checks. Entorno truchapp-production creado y regla main guardada; falta confirmar persistencia de no bypass y otros ajustes. Repo público, sin colaboradores invitados según captura. Aplicaciones conectadas, deploy keys y tokens no auditados. Aprobación de todos externos aún no confirmada.

## Contrato de destino, propuesto
En truchapp-production, nombres nuevos y exclusivos:
KEYSTORE_BASE64 → PROD_KEYSTORE_BASE64
KEYSTORE_PASSWORD → PROD_KEYSTORE_PASSWORD
KEY_ALIAS → PROD_KEY_ALIAS
KEY_PASSWORD → PROD_KEY_PASSWORD
El cambio de nombres evita que un job verificador acepte por error un secreto de repositorio cuando falte su copia de entorno. Comprobar que no existan los nombres PROD_ a nivel repo u organización. Los firmadores revisados mapearán esos nombres de entorno a sus variables de proceso actuales, sin cambiar la clave. No escribir valores en Git, chat, variables no secretas, outputs, logs, artefactos o argumentos de shell. El certificado público esperado se conserva en política de firma histórica. No regenerar la clave.

## Secuencia de activación única
1. Propietario confirma reglas guardadas del entorno, aprobación externa y Apps/deploy keys autorizadas (solo nombres/permisos; nunca valores). Confirmar inventario de destino vacío y fuente existente. Detener ejecuciones de firma concurrentes durante corte.
2. Preparar en rama aislada un procedimiento manual de migración, revisar diff y dependencias, sin acceso a secretos ni trigger en la rama. Revisión de propietario y PR protegido a main son necesarios antes de crear credencial temporal o ejecutar. No autorizar fusión por este documento.
3. Probar primero transporte y permisos con dato de prueba no confidencial, nombre distinto de los cuatro, solo destino local al mismo repositorio y entorno. Validar no exposición, manejo de fallo parcial, rechazo de rama ajena, nombres no permitidos y ausencia de sobreescritura no autorizada. No APK ficticio. Aún no se han realizado estas pruebas.
4. Para la operación real, evaluar autorización temporal del propietario fine-grained para este repositorio y Environments: write; GitHub API admite cifrado con clave pública del entorno y no devuelve valores existentes. El permiso permite administrar entornos, no se considera trivial. Si necesario, guardar credencial temporal únicamente en el entorno main restringido, nunca repo/chat. Solo job manual revisado de main con entorno protegido, sin checkout del candidato, acciones externas, cachés ni outputs sensibles. GitHub-hosted efímero. No usar GITHUB_TOKEN como si tuviera permiso administrativo. Verificar origen y destino por identidad fija, cifrado antes de escritura y éxito por metadatos; no realizar transferencias a destinos externos. No ejecución real hasta autorización explícita y revisión.
5. Copiar, no mover ni borrar. Prevalidar conjunto de destino vacío; si escritura parcial, bloquear y revisar estado sin sobrescribir automáticamente. Confirmar credenciales de destino mediante job separado de main que usa exclusivamente PROD_ y verifica acceso a la clave privada (operación criptográfica de desafío local sin APK), certificado histórico exacto y coherencia de credenciales sin publicar valores o derivados sensibles. Comprobar metadatos del entorno, sin prueba de firma de APK. Una validación de certificado público sola no demuestra disponibilidad de contraseña de clave privada.
6. Adaptar/retirar las tres rutas anteriores mediante cambios protegidos y revisados; evitar triggers históricos, serializar rutas de firma con ledger durable de etapa 6. No habilitar firma 4.0 antes de completar reserva de versión, política, verificación integral y fijación de dependencias. Actualizar referencia base acumulativa de forma controlada.
7. Antes de retirar secretos de repositorio, garantizar respaldo privado recuperable bajo control del propietario (no chat/artefactos públicos), verificar copia del entorno y plan de continuidad. Si no hay respaldo seguro, detener retirada y no declarar aislamiento. La copia interna por sí sola no aísla el laboratorio. No eliminar originales por este plan.
8. Una vez autorizada y comprobada la transición: retirar acceso redundante a nivel repo/organización, revocar credencial temporal y retirar su secreto, deshabilitar ruta de migración, comprobar que job de candidato no tiene acceso a claves, preservar evidencia no sensible. La primera compilación integral seguirá siendo una mejora HTML real, con pruebas físicas/datos reales todavía pendientes. Sin aprobación humana por entrega una vez activada la política; la configuración inicial sí es autorizada por el propietario.

## Bloqueos y estado
No se creó token, no se copiaron secretos, no se leyó su contenido, no se firmó ni compiló APK, no se modificaron workflows ni main. Este documento es un plan, no código de migración probado. Se requiere preparar/revisar el procedimiento ejecutable y demostrar su comportamiento con prueba no confidencial. No afirmar aislamiento hasta retirar el acceso redundante con recuperación asegurada.
Fuentes oficiales:
https://docs.github.com/en/rest/actions/secrets
https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets
https://docs.github.com/en/actions/reference/security/secure-use
