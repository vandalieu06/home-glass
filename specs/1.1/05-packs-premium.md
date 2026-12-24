# 05 — Packs Premium y Premium Plus

**Estado:** Implementada

## Purpose
Añadir los dos packs que faltan: Reforma PREMIUM (PRE/25705) y Reforma PREMIUM PLUS (PRE/25706).

## Context
- La clienta los ha incorporado en su último email. No existen en Odoo ni en `docs/presupuestos/`.
- Son un cambio de bañera por plato de ducha, como Basic y Basic Plus, con alicatado en todo el perímetro de la ducha.
- Premium Plus cuesta 0,24 € más que Premium. Es lo que indican el email y las plantillas, y se respeta.

## Proposed change
Dos packs creados solo con datos, sobre las specs 03 y 04:

| | Premium | Premium Plus |
|---|---|---|
| Total con IVA | 2.974,18 € | 2.974,42 € |
| Plato Nature | Blanco | Blanco, Gris Cemento, Gris Antracita |
| Azulejo | Blanco mate o brillo, 30x60 o 30x90 | A elegir por la propiedad (informativo) |
| Grifo | STAR | STAR |
| Mampara A20 transparente | Blanca | Blanca, negra, aluminio brillo |

- Importes por concepto: tabla de la spec 03.
- Producto de mano de obra «Reforma Premium» (1.440 €), común a los dos.
- Orden en `/reformas/packs`: Basic, Basic Plus, Premium, Premium Plus, Integral Basic, Integral Premium. Se cambia arrastrando en «Packs web».
- Descripciones cortas de las tarjetas y traducciones a catalán e inglés.

## Technical decision
- **Sin código específico.** Si alguno de estos packs lo necesitara, la spec 04 estaría incompleta y se corregiría allí.
- Usan la imagen de ejemplo hasta que la clienta suba las suyas (spec 1.0/09).

## Affected files
- `selector_packs/data/10_packs_premium.xml` (nuevo)
- `selector_packs/i18n/*.po`, `migrations/15.0.1.1.3/post-migrate.py`
- `docs/presupuestos/premium.md` y `premium_plus.md` (nuevos)

## Tests
1. `-u selector_packs` sobre una copia de producción crea los dos packs, y repetirlo no los duplica.
2. Presupuesto completo de cada uno: total exacto y opciones de la tabla.
3. Los 6 packs aparecen en orden en los 3 idiomas, en móvil y escritorio.

## Acceptance criteria
- Los 6 packs están en la web con su precio y sus opciones.

## Notas de implementación
- Los dos packs están completos en `data/10_packs_premium.xml`: no ha hecho falta código.
- La migración fija también el orden: los integrales pasan detrás. Si la clienta los había reordenado, tendrá que repetirlo.
- Se publican directamente, con la imagen de ejemplo hasta que la clienta suba las suyas.
