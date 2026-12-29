# Registro verificable
## 2026-12-29 — TruchApp / laboratorio Android
- ZIP de la base main: código Android 161, versionName 4.16.99; revisión laboratorio 165. ZIP y workflow aportados coinciden internamente; blob ZIP en main coincide con archivo aportado. Ver PROJECT_STATE.json.
- README del ZIP documenta rev. 161 compatibilidad WebView antiguo; 162 interacción ADB y Playwright; 163 formularios; 164 rendimiento con Perfetto/dumpsys; 165 sonda 5 s, configuración por stdin, adaptación API 29 y perfilado 120 s. No implica aprobación de todas las pruebas.
- Ejecución 10: build-lab, browser-interactions, API 33 y 35 exitosos; API 29 falló por limpieza Perfetto tras capturar traza. Ver KNOWN_ISSUES.md.
## AutoLab etapa 1
- Rama autolab/connection-check, commits 37be75e9f2dea673c2fc9f89f3baa9248db35fab y b8513bed695f79aea186114d554d61adfc7e607a: escritura y actualización con relectura exacta. Diff: solo autolab/CONNECTION_CHECK.txt.
- Consulta de ejecución 52588442247, trabajos y logs; descarga del artefacto 18174031548 API 29. ZIP de artefacto: 108 entradas, integridad correcta mediante testzip.
## AutoLab etapa 2
- Rama autolab/project-memory: crear memoria documental pública sin secretos ni cambios de aplicación. Validar relectura de archivos y comparación de ramas antes de declarar completada. La memoria no modifica el versionCode, revisión Android ni el estado CI.

- Verificación: ocho archivos recuperados desde GitHub, tres JSON válidos, coherencia de la ejecución 10 y comparación contra main: exclusivamente ocho archivos nuevos en autolab/. Etapa 2 completada documentalmente; falta probar recuperación en un chat nuevo real. Siguiente: etapa 3.

## AutoLab etapa 3 (parcial)
- Ramas autolab/baseline-165, autolab/development y autolab/recovery-check creadas desde 19c412c82c21fd99b54f2eb0749eca40a18f076c. ZIP y ambos workflows coinciden con base.
- Simulación y reversión de cambio documental; mismo árbol Git ee34d9ac0128ed60c98e6898da9b3141cda9aec5. main intacta, sin cambios de aplicación. Evidencias y procedimiento en VERSION_CONTROL.md.
- GET confirma main protected:false y lista de rulesets vacía. Pendiente activación manual y verificación. No declarar etapa 3 completa ni release certificado.

- Usuario creó regla clásica para main; API confirma protected:true, commit original sin cambios. Detalle de regla API devuelve 403; ajustes observados en captura. Baseline-165 aún no protegida; falta regla de solo lectura.

- Cierre etapa 3: usuario creó regla de autolab/baseline-165; listado de ramas confirma protected:true para main y baseline-165, ambas en 19c412c82c21fd99b54f2eb0749eca40a18f076c. Development disponible sin cambios. Detalles individuales de protección no comprobados por API. Siguiente etapa: 4, transferencia automática.

## AutoLab etapa 4 (parcial)
Se verificó rama autolab/transfer-check, commit 1544030b6b865450296df01182f61255232afafa, workflow aislado y script de reconstrucción por parche. Run 52605091744 exitoso, artefacto 18178683955. Reporte: 418 entradas, CRC pass, único cambio tools/test-lab/baseline.md, candidato SHA-256 2349f09a22db2302e8c17318bc61aab5230c8706dd5374ed84805aacfcb3e3e8, 5253074 bytes, Android 161/4.16.99, lab 165. Subida directa completa falló por h2; falta validar cambio real y publicación de candidato. Main y baseline intactas.

## AutoLab etapa 4
- Verificada lectura del ZIP completo y SHA-256; subida binaria completa falló por conexión. Alternativa incremental implementada en autolab/transfer-check. Prueba local y CI exitosas; candidato cloud descargado idéntico byte por byte, 418 entradas, CRC OK, solo un documento de prueba modificado. Seis pruebas negativas locales aprobadas. Ejecución 52605091744 y detalles en TRANSFER.md. main, baseline y desarrollo intactos. No APK nuevo. Siguiente: etapa 5.

## Etapa 4 — verificación adicional de fuente
Rama autolab/transfer-code-check, commit 1fd638787d6a013a809873ad109d86719896c1ee; run 52606463932, job 162785336740, artefacto 18179793457. Cambio sintético y no destinado a release en bottom-nav.js: atributo de prueba, accesibilidad previa conservada en prueba Node con DOM simulado. 418 entradas, 417 idénticas, CRC correcto; candidato SHA-256 2991994a5861fcd1d475d226f27a6fc069659f5082b35928724fc3b9781aea78 (5253105 bytes). Descarga coincide byte a byte con reconstrucción local. Publicado como artefacto de prueba, no como ZIP permanente en rama de desarrollo. Main y baseline intactas. Siguiente etapa 5, compilación automática.

## AutoLab etapa 5 — primera compilación automática (en curso)
Rama autolab/build-check, commit cc000c6700e8035ab0e3be886e5ade46c923684d. Workflow .github/workflows/autolab-build-check.yml con push limitado a rama y rutas, permisos de lectura, firma descartable y concurrencia. Run 52607359052, job 162788467428. Disparo automático, reconstrucción y rechazo de manifiesto con base incorrecta aprobados. Compilación en curso al registrar; falta comprobar APK y artefactos. No se modifica main ni baseline; no es release.

- Run 52607359052 falló antes de Gradle: prepare.py requiere RUNNER_TEMP/truchapp-lab-src. Se conservó la protección y se corrigió únicamente la ruta del workflow en c9da04d13a3dba17300d78bc21eeb93e5e3fbcc2. Registro de fallo disponible en artefacto 18181213239. Pendiente comprobar la ejecución corregida.

## AutoLab etapa 5 — cierre de la prueba de compilación
Run 52607610203, commit c9da04d13a3dba17300d78bc21eeb93e5e3fbcc2, job 162789306247, éxito automático por push. Gradle BUILD SUCCESSFUL in 1m 22s. Artefacto 18180957335 descargado y abierto: 6 archivos, CRC correcto. ZIP candidato 5253105 bytes, SHA-256 2991994a5861fcd1d475d226f27a6fc069659f5082b35928724fc3b9781aea78, 418 entradas. APK debug x86_64 23335288 bytes, SHA-256 3e4506219713c973e101480304e03fbf62b15490bd8e5298b03469b660e51b5c, CRC correcto, 255 entradas, manifest y DEX presentes. JS empaquetado idéntico byte a byte al candidato. Firma v1/v2 aprobada por apksigner en CI; advertencias META-INF presentes; no es firma de producción. Rechazo de base equivocada aprobado; fallo previo de ruta corregido y recuperado sin tocar ramas protegidas. Concurrencia configurada, no probada con pushes simultáneos. Etapa 5 completada en alcance de build aislado. Pendiente etapa 6: emuladores sobre el mismo candidato, laboratorio integral y fallo API 29. Publicación persistente y mejoras reales aún pendientes; no instalar APK de laboratorio.

## AutoLab etapa 6 — integración y primera ejecución
Rama autolab/lab-check, commit a22eec2bbdc68110f4b7fb0d3a5933fae98146d4, run 52609551627. Workflow integrado: build candidato, matriz Android 29/33/35 y Chromium sobre artefacto de mismo run. Se valida SHA-256, commit, CRC e identidad JS. Corrección experimental del cleanup Perfetto API 29 solo en copia temporal del harness, fallback root/unroot restringido a emulador verificado. Pruebas locales 17+6 aprobadas, verificación de artefacto previo y rechazo de commit erróneo aprobados. CI en curso; no certificar hasta recuperar resultados. Detalles LAB_INTEGRATION.md.

- Actualización de ejecución: candidato compilado correctamente, artefacto 18182821672 recuperado, CRC correcto (6 entradas). ZIP SHA-256 2991994a5861fcd1d475d226f27a6fc069659f5082b35928724fc3b9781aea78; APK SHA-256 ab8e2530b036932273c27da15eb9a650007c15dd37d9b3c57a37729e146290ee (23335287 bytes). Verificador local confirma identidad del ZIP y APK del mismo run. Cuatro jobs de laboratorio en ejecución al consultar. main y baseline siguen protegidas y en commit original.
