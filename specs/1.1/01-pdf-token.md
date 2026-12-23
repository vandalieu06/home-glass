# 01 — PDF del presupuesto protegido con token

**Estado:** Implementada (2026-12-23), aceptada

## Purpose
Que solo pueda descargar un presupuesto quien lo ha pedido o un usuario interno con permiso, y que un formulario público no pueda modificar contactos existentes.

## Context
- `/print/presupuesto/<id>` es `auth='public'` y usa `sudo()` sin más comprobación (`controller/main.py`, `print_presupuesto`). Los ids son correlativos: cambiando el número se obtienen nombre, email y teléfono de otros clientes. Comprobado en local sin iniciar sesión.
- `sale.order` ya hereda `portal.mixin`, con `access_token` y `_portal_ensure_token()`.
- `_create_or_get_partner` busca por email y sobrescribe nombre y teléfono del contacto que encuentre.

## Proposed change
1. `create_lead` genera el token con `_portal_ensure_token()` y devuelve `pdf_url` (`/print/presupuesto/<id>?access_token=...`).
2. `print_presupuesto` entrega el PDF si el token coincide o si el usuario es interno y tiene lectura sobre el pedido. En otro caso, 404.
3. `selector.js` guarda y abre `pdf_url`.
4. Un contacto existente solo se reutiliza si coinciden email, nombre y teléfono. Si no, se crea uno nuevo; el existente nunca se modifica.

## Technical decision
- **404 y no 403**, para no revelar qué números existen.
- **Comparación con `consteq`**, como hace el portal de Odoo.
- **Se reutiliza el token de Odoo** en lugar de crear uno propio.
- **Contacto nuevo si los datos no coinciden.** Guardar el teléfono solo en el lead no basta: Odoo lo copia al contacto. Y si el pedido usara el contacto existente, el PDF mostraría sus datos a quien solo conoce el email. A cambio, puede haber contactos duplicados, que se fusionan desde Odoo.
- El token no caduca: el cliente puede volver a su PDF. Los enlaces antiguos sin token dejan de funcionar.

## Affected files
- `selector_packs/controller/main.py`
- `selector_packs/static/src/js/selector.js`

## Tests
1. Sin sesión: sin token, con token erróneo y con el token de otro pedido → 404.
2. Sin sesión y con el token correcto → PDF.
3. Usuario interno con permiso, sin token → PDF. Usuario de portal → 404.
4. Pedir presupuesto desde la web y descargar el PDF al terminar.
5. Email de un contacto existente con otro nombre o teléfono: el contacto no cambia, se crea otro y el PDF muestra solo los datos enviados.
6. Mismos email, nombre y teléfono (aunque cambien mayúsculas, espacios o el prefijo): se reutiliza el contacto.

## Acceptance criteria
- Ningún presupuesto se obtiene cambiando el número de la URL.
- La descarga al final del selector sigue funcionando.

## Notas de implementación
- **Verificado en local:** los 6 tests. 12 casos de acceso por HTTP (sin token, erróneo, de otro pedido, presupuestos antiguos, usuario de portal, usuario interno con y sin permiso) y el recorrido completo en Chromium, con descarga del PDF y sin errores de JavaScript.
- Una pantalla final guardada en el navegador antes de este cambio no tiene `pdf_url`: se muestra sin el botón de descarga.
- No requiere actualizar el módulo; basta con reiniciar Odoo.
- De paso, se separa el icono del texto en los botones (`.hg-btn .fa`).
