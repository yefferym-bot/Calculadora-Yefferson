# Transferencia incremental — etapa 4
Fecha: 2026-12-29. Estado: completada para flujo incremental probado; subida directa de ZIP grande no verificada.
Rama experimental: autolab/transfer-check. Commit verificado: 1544030b6b865450296df01182f61255232afafa.
Base main/baseline-165: 19c412c82c21fd99b54f2eb0749eca40a18f076c; SHA-256 ZIP: 240f2da275ef1a797cb3e7bdf91a693acaa7772e22d044ed89d4fa1d68193f76; 5253028 bytes; 418 entradas; versionCode 161; versionName 4.16.99; lab 165.
## Método
1. Leer y verificar base autorizada; comparar commit, blob y SHA-256.
2. Preparar un manifiesto JSON con schema_version 1, base_sha256 y changes. Cada cambio reemplaza una entrada existente mediante content_base64, o añade texto a esa entrada con append_utf8, indicando path, before_sha256 y after_sha256. Revisar alcance y autorización; no introducir secretos, no reducir pruebas.
3. Subir manifiesto y usar autolab/transfer/apply_zip_patch.py en rama aislada; genera ZIP nuevo, nunca sobrescribe base. Valida rutas, duplicados, hashes, CRC y comparación de todas las entradas. Límites actuales: 40 reemplazos, 2 MiB por entrada, manifiesto 8 MiB (límite de herramienta puede ser menor), sin creación/eliminación/renombre de entradas, sin enlaces simbólicos.
4. Prueba GitHub Actions .github/workflows/autolab-transfer-check.yml: push solo a autolab/transfer-check y rutas definidas; permisos contents:read, timeout 5 minutos, candidato NO-INSTALAR y reporte como artefacto de 1 día. Es una prueba específica de transferencia (no compilación ni integración a producción), no reutilizar sus constantes de prueba como validación genérica.
5. Consultar ejecución y descargar artefacto. Verificar SHA-256, CRC, versión y cambios antes de aceptar candidato. Etapa 5: conectar preparación de candidato con compilación automática aislada; no modificar workflow firmado ni main sin aprobación.
## Evidencias
Lectura de ZIP completo por API: hash coincide. Intento de subir ZIP completo con comentario de prueba a create_blob: error de conexión HTTP/2; no se registró commit. No afirmar que subida binaria grande funciona.
Prueba local: solo tools/test-lab/baseline.md recibió marcador de prueba; 417 entradas idénticas, 418 totales, CRC OK. Rechazadas base incorrecta, hash anterior/posterior incorrecto, ruta traversal, duplicado y entrada ausente, sin generar salida.
Blobs del script y manifiesto idénticos a archivos probados: 5e1d5e5c10851dd6e4b2a113ce5177abda41c9e6 y c1a0a9074e5d0f8fd7dba5fac9776f16f2e424a9.
Ejecución cloud 52605091744, job 162780648502 success, artefacto 18178683955: https://github.com/yefferym-bot/Calculadora-Yefferson/actions/runs/52605091744
Descarga y verificación local del artefacto: ZIP interno byte por byte idéntico al candidato local, SHA-256 2349f09a22db2302e8c17318bc61aab5230c8706dd5374ed84805aacfcb3e3e8, 5253074 bytes, CRC OK; 418 entradas; solo documento de prueba modificado. Reporte confirma Android 161 / 4.16.99, lab 165. Artefacto temporal puede caducar, evidencia persistente aquí.
Main y baseline-165 protegidas e intactas; development en base; diff transfer-check solo script, manifiesto y workflow de prueba. No APK nuevo, no pruebas Android nuevas, no merge, sin infraestructura de pago contratada. Fallo API 29 del laboratorio sigue pendiente. No se certifica versión de producción.
