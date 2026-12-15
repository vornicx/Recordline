# Aceptación del flujo de entrenamiento

Fecha de verificación: 2026-12-15. Entorno: Chrome de escritorio y Worker local
(`PORT=4375 node local.mjs`), Windows. Los cuatro registros propios eran
ficticios. No se envió ningún dato a un proveedor de entrenamiento.

## Ingeniería de datos

- [x] **Archivos propios → JSONL.** Desde la portada: **Build a training dataset**
  → **prepare your files**. Cargar un CSV Windows-1252 con columnas `entrada`
  y `salida`. En **Choose columns**, mapear y comprobar la vista previa con
  acentos. Aplicar, abrir **Prepare files** y descargar `train.jsonl`. Chrome
  verificó dos ejemplos UTF-8 y cero peticiones desde la importación a la descarga.
- [x] **Decisiones explícitas.** La exportación mostraba 0 de 2 decisiones humanas.
  No equiparar «sin alertas» con «revisado». En el piloto guiado, **Check any
  example** → **Keep** hizo que el contador cambiara de 0/2 a 1/2.
- [x] **Fuentes públicas.** En **Find datasets** comprobar la licencia y confirmar
  el permiso antes de descargar el starter español fijado a una revisión. En
  **Project Sources → Add a project handoff**, inspeccionar el archivo y volver
  a confirmar el permiso. Descargar el kit: 30 filas de entrenamiento y 10 de
  evaluación.
- [x] **Evaluación aislada e integridad.** Añadir un JSONL propio como Training
  y repetirlo como Evaluation: el kit queda bloqueado con aviso de solapamiento.
  Sustituir Evaluation por un lote diferente: el ZIP se habilita. Validar
  ambos ZIP reales con `python run.py validate`; la prueba
  `test_browser_kit_artifacts_preflight_and_provider_formats` comprueba también
  que se rechaza un split alterado y que no se exportan originales, etiquetas
  privadas ni notas de revisión.
- [ ] **Límite de la garantía.** El validador detecta coincidencias normalizadas,
  no paráfrasis ni relaciones semánticas. Agrupar manualmente por documento,
  conversación u origen. El kit no copia la procedencia detallada; conservarla
  en el proyecto local y completar la atribución pública antes de compartir.
  XLSX, PDF y conectores con credenciales no forman parte de este flujo.

## Ingeniería de IA

- [x] **Repetir un entrenamiento local.** Extraer el ZIP, preparar un entorno
  Python con PyTorch 2.8 y `python -m pip install -r requirements.txt`; ejecutar
  `python run.py validate`, `python run.py fetch-base --base base`, y
  `python run.py train --base base --device cpu --epochs 1 --output result`.
  En esta verificación se reutilizó una copia local del checkpoint fijado,
  cuyos archivos verificó el runner antes de entrenar.
- [x] **Comparar base y adaptado sobre las mismas filas reservadas.** Dos
  ejecuciones reales en CPU, con una época, informaron
  `"reload_parity": true`. El kit propio (2/2) dio pérdida
  4,6024 → 4,5978, exactitud 0/2 → 0/2 y 5,5 s de ejecución del runner.
  El kit público (30/10) dio 6,3232 → 6,0089, exactitud 0/10 → 0/10 y 15,1 s.
  Los tiempos excluyen instalación y descarga. **La exactitud no mejoró**:
  esto demuestra el recorrido, no un modelo apto para producción.
- [x] **Formatos contrastados localmente.** El mismo test comprueba cada fila
  generada contra la estructura documentada: [AutoTrain](https://huggingface.co/docs/autotrain/llm_finetuning)
  usa `text`; [OpenAI](https://platform.openai.com/docs/guides/supervised-fine-tuning)
  y [Mistral](https://docs.mistral.ai/resources/deprecated/finetuning/text-vision-finetuning)
  usan `messages`; [Vertex AI](https://cloud.google.com/vertex-ai/generative-ai/docs/models/gemini-supervised-tuning-prepare)
  usa `contents` con `parts` y roles `user`/`model`. OpenAI no está
  disponible para nuevos clientes de fine-tuning y Mistral marca la opción como
  obsoleta; no se presentan como rutas recomendadas.
- [ ] **No validado en ejecución:** CUDA, Colab, Kaggle, AutoTrain y trabajos
  gestionados. No se comprobó acceso, precio, cuota, región ni aceptación por
  una cuenta real. Para promoción, fijar criterio y umbral antes del piloto,
  medir contra la base y revisar fallos en un conjunto de prueba intacto.

## CTO / founder

- [x] **Demo reproducible sin cuenta de entrenamiento.** Mostrar el starter
  con su permiso, guardar el kit, validar su ID, ejecutar el CPU local y abrir
  `result/report.json`. Usar el ejemplo propio para enseñar mapeo y privacidad.
- [x] **Expectativas claras.** La guía indica qué archivo usa cada destino,
  qué datos salen del equipo, cómo estimar tiempo y coste sin prometer tarifas
  y cómo decidir si desplegar el adaptado. Los trabajos externos son manuales.
- [ ] **Antes de desplegar o usar datos de clientes.** Repetir la prueba en el
  preview publicado y revisar obligaciones de licencia, privacidad y retención.
  No usar una reducción de pérdida como prueba de tracción o calidad.

## Evidencia reproducible

- `python -m unittest discover -s runner -v` → `Ran 19 tests`, `OK`.
- `node --check`: 12 módulos/scripts, incluidos `local.mjs`, `src/*.mjs`
  y `public/tools/sources/training-kit.js`.
- Builds: `python scripts/build_offline.py <zip-nuevo>` y
  `python scripts/package_worker.py <directorio>`. Ejecutar `git diff --check`.
- ID del kit propio de la primera verificación (formato v1):
  `95d0208633cdab51f836c5d209553e4c6177acc5e378fba89a3c6c82909e382c`.
  ID del kit público:
  `4fe5184e84a629ae07bb7a2ce1aaf12149eff37c79e0b39c71c4c715dec2bd85`.
- Evidencia de la sesión (fuera del repositorio, en el directorio hermano
  `audit/`): `check-full-flow.cjs`, `full-flow-browser.log`,
  `full-flow-cpu.log`, `full-flow-public-cpu.log` y capturas
  `screens/full-flow-mapping.png`, `screens/full-flow-public-source.png`,
  `screens/full-flow-kit.png`, `screens/full-flow-training-options.png`.
