# E2 — cotejo de vehículos extraídos frente a los informes originales NHTSA

**Fecha:** 2026-11-25. **Origen del resultado:** `pdf_campaigns.json` aportado por el operador, cotejado con los PDFs públicos originales NHTSA (páginas visibles del informe). **Estado:** 9/9 entradas de vehículos coinciden en marca, modelo y año/rango.

## Campaña 24V911 — informe 24V-911

Fuente: https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V911-4801.PDF

| Entrada | Extraído | Página del PDF original | Resultado |
|---|---|---:|---|
| 1 | TOYOTA RAV4, 2024–2024 | 1 | Coincide |
| 2 | LEXUS NX, 2025–2025 | 2 | Coincide |

**Metadatos:** fecha de presentación `2024-12-05`; fabricante Toyota Motor Engineering & Manufacturing; 4 páginas; **70 unidades potencialmente involucradas en la campaña total**; `sha256=3520d84e3ce0db53d1e540a854e577c23b48a7ee9a773c080bdc2f74bcc3ed1f` (valor comunicado por operador).

**Pistas no validadas:** `brakes` y `steering`; la mención a `steering knuckle` en la descripción del componente no implica otro defecto independiente de dirección. Evitar contar dos defectos/categorías por palabras clave.

## Campaña 25V059 — informe 25V-059

Fuente: https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V059-6496.PDF

| Entrada | Extraído | Página del PDF original | Resultado |
|---|---|---:|---|
| 1 | TOYOTA Camry Hybrid, 2025–2025 | 1 | Coincide |
| 2 | LEXUS NX250, 2025–2025 | 2 | Coincide |
| 3 | LEXUS NX350, 2025–2025 | 2 | Coincide |
| 4 | LEXUS NX350h, 2025–2025 | 3 | Coincide |
| 5 | LEXUS RX350, 2024–2025 | 3 | Coincide |
| 6 | LEXUS RX350h, 2024–2025 | 4 | Coincide |
| 7 | LEXUS RX500h, 2024–2025 | 4 | Coincide |

**Metadatos:** fecha de presentación `2025-02-06`; fabricante Toyota Motor Engineering & Manufacturing; 7 páginas; **40.922 unidades potencialmente involucradas en la campaña total**; `sha256=11cbfe90a178559f421c1974ad5886efe7bb5a38a95e944f4fe80574bb838851` (valor comunicado por operador).

**Pistas no validadas:** `seat_belts`; consistente con la descripción de cinturón de seguridad central de la segunda fila, pero asignación taxonómica final corresponde a E3/P2.

## Revisión de estructura y privacidad

- El usuario confirmó que la salida no tiene datos personales. El JSON compartido contiene solo fabricante, marcas/modelos/años, campañas, fechas, población **total de campaña**, palabras clave no validadas, procedencia, métricas del procesamiento y SHA-256; no incorpora direcciones, teléfonos, VIN, nombres personales ni texto íntegro.
- La evaluación se limita a **los dos documentos proporcionados y su salida JSON**; no constituye auditoría de toda la base MongoDB ni garantía absoluta de anonimización de futuras fuentes.
- Los 9 elementos son **entradas de vehículos dentro de 2 campañas**; el número de entradas **no representa cantidad de recalls distintos**.
- **No sumar 70 + 40.922 a fact_recall por cada vehículo**. Se requiere unión controlada por identificador de campaña y política de duplicados frente a los datos de la API.
- Conservar `manual_review_required=true` en el JSON hasta aprobación del contrato y la clasificación gerencial: coincidencia de modelos/años no es una revisión integral de calidad de datos.

## Conclusión de E2-03

**Tercer formato PDF validado operacionalmente y con correspondencia de modelos/años verificada (9/9).** Cierre de la extracción E2-03 con reserva de integración E3 y taxonomía P2. Aún faltan criterios de integración E1/GenAI y E3/C1 para finalizar el PR #2.

Fuentes originales: [NHTSA 24V-911](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V911-4801.PDF) y [NHTSA 25V-059](https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V059-6496.PDF).
