# Contrato E1 — clasificación asistida de quejas (GenAI + baseline), versión e1-genai-1

Estado: implementado en `feat/orquestacion-ia` y probado offline con narrativas **sintéticas** y un proveedor falso. **No hay ejecución con un modelo GenAI real** ni evaluación con etiquetas humanas reales. E1-02 y E1-03 quedan abiertos hasta registrar esa evidencia. Decisiones del 2026-11-26 (E1): proveedor agnóstico, sin ejecución real por ahora; categorías provisionales; envío externo solo con revisión humana previa.

## Componentes (`src/genai/`)
| Módulo | Función |
|---|---|
| `schema.py` | Carga `config/genai_categories.json` y valida estrictamente la salida JSON del modelo |
| `prompt.py` | Prompt versionado (`PROMPT_VERSION = e1-prompt-2`: incluye componentes NHTSA por categoría) |
| `baseline.py` | Línea base determinista por palabras clave (`e1-baseline-1`) |
| `classifier.py` | Orquesta baseline + GenAI, puerta de revisión, salidas |
| `evaluation.py` | Exactitud, abstención y matriz de confusión contra etiquetas humanas |
CLI: `python -m scripts.run_genai_e1 {classify|sign-review|check-taxonomy|evaluate}` (ver docstring).

## Categorías
`config/genai_categories.json`, versión `genai-categories-0.2-provisional`: **las 15 categorías de la taxonomía que usa E3 (dueño P2)**, derivadas del Gold real (`categoria_taxonomia` en `vw_severidad` y en los CSV de componentes), con los componentes NHTSA observados por categoría. `OTRO` es la abstención y `MULTISISTEMA` es un alias de abstención (decisión P2 del 2026-11-26): si el modelo o un revisor humano la usa, se trata como `OTRO`. La ADR-0003 mencionaba 10 categorías; prevalece la taxonomía de P2. Las descripciones y palabras clave las propuso E1 y están pendientes de revisión de P2. `EQUIPAMIENTO_RETENCION_INFANTIL` no aparece en los CSV de componentes del Gold; su descripción es una propuesta.

Comprobación de alineación (falla si la taxonomía del Gold cambia):
```bash
python -m scripts.run_genai_e1 check-taxonomy --release <release Gold E3>
```
Resultado 2026-11-26 sobre el snapshot real `run-a8017a43…`: `aligned: true`, sin categorías faltantes ni sobrantes.

## Reglas de salida (ADR-0003)
- El modelo debe responder solo `{"categoria", "confianza", "evidencia"}`. Cualquier desviación (JSON inválido, claves extra o faltantes, categoría fuera de lista, confianza fuera de [0,1], error del proveedor) se convierte en `OTRO` con revisión y un `motivo` explícito. Nunca lanza excepción ni acepta categorías inventadas.
- Confianza ≤ 0,4 → abstención `OTRO` (`motivo = confianza_baja`).
- Revisión humana si: abstención, confianza < 0,6, caso crítico (choque, incendio, lesionados o fallecidos) o discrepancia baseline↔GenAI.
- `validado_humano` siempre sale `false`; solo una revisión registrada puede cambiarlo.
- La "confianza" del modelo es autodeclarada, no una probabilidad calibrada.

## Puerta de envío a un modelo externo
GenAI solo se invoca si se cumplen las tres condiciones:
1. bandera explícita `--allow-external` / `allow_external=True`;
2. manifiesto `<lote>.review.json` (`e1-narrative-review-1`) con `reviewed_by_human=true`, `pii_found=false` y `input_sha256` igual al hash del lote. Lo genera `sign-review` **después** de que una persona lea el lote;
3. un proveedor (`--provider modulo:fabrica`) con `name`, `model` y `complete(system, user) -> str`. El repositorio no incluye ninguno; la clave iría en `GENAI_API_KEY` u otra variable de entorno del proveedor, nunca en código.
Si falta alguna, solo corre el baseline y `summary.json` registra `genai_skipped_reason`. Antes del envío se vuelve a aplicar `redact` de E2 y el texto se recorta a 2000 caracteres.

## Entradas
JSONL de E2 generado con `python -m scripts.run_e2 --include-narratives --out <carpeta local>`. Se usa el campo `summary_sanitized_provisional`, solo para quejas. Es texto provisional local: **no se sube a Git, Atlas ni al paquete E3**.

## Salidas (carpeta nueva por corrida, p. ej. `data/e1_genai/<id>/`, ignorada por Git)
- `classifications.jsonl`: identificadores, vehículo, `critico`, `baseline_*`, `genai_*` (si aplica) y `validado_humano`. No incluye la narrativa. `genai_evidencia` puede citar un fragmento del texto, por eso la carpeta es local.
- `review_queue.csv`: filas que requieren revisión, con columnas vacías `categoria_humana`, `revisor_rol` y `notas` para completar.
- `summary.json`: versiones (categorías, prompt, baseline), hash del lote, proveedor/modelo, conteos y motivo si no se usó GenAI.
`evaluate` compara `classifications.jsonl` con las etiquetas humanas completadas: exactitud, tasa de abstención, exactitud sin abstención, matriz de confusión y acuerdo baseline↔GenAI. Solo describe la muestra etiquetada.

## Pendiente para cerrar E1-02/E1-03
- Elegir proveedor, implementar su adaptador fuera del núcleo y hacer una ejecución real documentada sobre un lote revisado.
- Etiquetado humano de una muestra y `evaluate`. La validación de 150 quejas con 30 de doble etiquetado de la ADR-0003 **no se ha realizado**.
- Revisión P2 de descripciones y palabras clave (las categorías ya siguen su taxonomía).
- Integración con C1 (`fact_queja.categoria_genai/confianza_genai/validado_humano`): requiere acuerdo con E3. No se escribe en PostgreSQL desde E1.

## Avisos
Clasificación asistida, no decisión gerencial. Las quejas NHTSA son reportes públicos no verificados; queja↔recall es un proxy. `pii_screened` y el saneamiento automático no equivalen a anonimización absoluta.
