# 10 — Privacidad, eliminación de datos y protección del formulario

**Estado:** Pendiente de confirmar

## Purpose
Que la web informe de cómo se usan los datos, que cualquier persona pueda pedir que se borren y Home Glass lo resuelva en un clic, y que el formulario público no se pueda usar para llenar Odoo de presupuestos falsos.

## Context
- El formulario del selector pide nombre, email y teléfono sin ningún aviso ni enlace de privacidad.
- El pie de la web enlaza a `/legal`, `/privacy` y `/cookies`, que eran enlaces de ejemplo: las tres páginas están sin crear (404).
- Odoo 15 no trae ninguna herramienta para buscar y borrar los datos de una persona.
- Un mismo email puede tener varios contactos: el selector crea otro si no coinciden nombre y teléfono (spec 01).
- El formulario no limita los envíos, y cada uno crea contacto, oportunidad y presupuesto.
- `selector.js` escribe datos en la consola del navegador (`DEBUG = true`) y pide una imagen a un servicio externo (`placehold.co`).

## Proposed change
**Aviso en el formulario**
1. Bajo los campos: quién trata los datos, para qué, qué derechos hay y enlace a la política de privacidad.
2. Casilla obligatoria «He leído la política de privacidad». Se guarda la fecha en la oportunidad.
3. No se envía publicidad: no hay casilla para ello y los textos legales no la mencionan. El aviso actual de sus presupuestos sí la menciona; hay que quitárselo.
4. Aviso y enlace también en `/contactus`.

**Páginas legales**

5. Aviso legal, privacidad y cookies en los 3 idiomas, con los datos de la empresa tomados de Odoo. Se editan desde la web.
6. Los textos son un borrador que debe revisar la asesoría de la clienta antes de publicar.

**La persona pide que se borren sus datos**

7. Página «Eliminar mis datos», enlazada desde la política de privacidad. Solo pide el email.
8. Responde siempre lo mismo, exista o no ese email, para no revelar quién es cliente.
9. Si existe, le llega un correo con un enlace de un solo uso, válido 24 horas. Al confirmarlo se crea la solicitud. Así nadie puede pedir el borrado de otra persona.

**Home Glass lo resuelve**

10. Pantalla «Solicitudes de datos», con aviso al responsable y fecha límite de 1 mes.
11. Si la petición llega por teléfono, email o mensaje, el botón «Eliminar datos personales» del contacto abre lo mismo.
12. Antes de borrar se ve la lista de lo que se elimina y lo que se conserva:

| Situación | Qué se hace |
|---|---|
| Solo pidió presupuestos | Se borran contacto, oportunidades, presupuestos, PDF, mensajes y correos |
| Tiene pedidos confirmados o facturas | Se conservan esos documentos y los datos fiscales; se borra el resto, incluidos email y teléfono, y se archiva el contacto |
| Es usuario interno o la propia empresa | No se permite |

13. Se avisa por correo del resultado. Queda registrado qué día y qué se hizo, sin datos personales.

**Protección del formulario**

14. Campo trampa invisible y tiempo mínimo de envío, contra robots.
15. Máximo de 5 presupuestos por email y hora, y un tope general por hora que avisa a Home Glass.
16. `DEBUG = false` y sin la imagen externa.

## Technical decision
- **El borrado lo confirma una persona**, no es automático: hay que comprobar si existen facturas, y no se puede deshacer.
- **Las facturas no se borran:** hay obligación legal de conservarlas (6 años según el Código de Comercio).
- **Sin reCAPTCHA de Google al principio:** el módulo ya está instalado, pero envía datos a Google y obliga a declararlo. Se activa solo si las otras medidas no bastan.
- **No se guarda la IP:** es un dato personal más y no hace falta para estos límites.
- Se borra por email normalizado, para alcanzar todos los contactos de la misma persona.
- Las copias de seguridad no se modifican; si se restaura una, hay que repetir los borrados desde el registro.

## Decisiones que faltan
| Tema | Propuesta |
|---|---|
| ¿Cómo y quién recibe las solicitudes? | En Odoo, con un aviso por email a la persona que elijan |
| ¿Borrar solos los presupuestos no aceptados pasado un tiempo? | Sí, a los 12 meses, en una spec posterior |
| Textos legales | Borrador nuestro, revisado por su asesoría |

## Affected files
- `selector_packs/models/hg_data_request.py` (nuevo), `security/ir.model.access.csv`, `data/12_privacidad.xml` (nuevo)
- `selector_packs/controller/main.py`, `controller/privacy.py` (nuevo), `static/src/js/selector.js`
- `selector_packs/views/website_legal.xml`, `views/hg_data_request_views.xml` (nuevos), `views/templates.xml`, `i18n/*.po`

## Tests
1. Sin la casilla de privacidad, el servidor rechaza el envío, no solo el navegador.
2. Las tres páginas legales y sus enlaces responden en los 3 idiomas.
3. La respuesta de «Eliminar mis datos» es idéntica con un email existente y con uno inventado.
4. El enlace del correo no sirve dos veces ni pasadas 24 horas.
5. Persona con dos contactos y solo presupuestos: no queda rastro de su nombre, email ni teléfono en la base de datos.
6. Persona con factura: la factura se imprime igual que antes y el resto desaparece.
7. El sexto presupuesto en una hora con el mismo email se rechaza con un mensaje claro.

## Acceptance criteria
- Nadie deja sus datos sin saber quién los trata y cómo borrarlos.
- Home Glass atiende una solicitud en menos de un minuto.
