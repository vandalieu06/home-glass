# AGENTS.md

## Entorno local (Mac con Docker/OrbStack)

- Odoo **15.0** en `http://localhost:8071`, base de datos `home-glass-dev`, contenedor `home-glass-web-1` (BD: `home-glass-db-1`, PostgreSQL 16). Correo saliente en mailpit: `http://localhost:8028`.
- Es una **copia neutralizada de producción**: crons, pagos, SMS y servidores de correo apagados. Contiene datos reales de clientes: no sacarlos de la máquina.
- Credenciales locales: usuario `admin`, password `admin`. Nunca reutilizarlas fuera de local.
- El stack vive en `server/`, que es **local y no se sube al repo** (`.git/info/exclude`). El repo se monta en `/mnt/extra-addons-extra` (solo lectura).
- Desde `server/`:

  ```bash
  ./ctl.sh up | down | restart      # restart basta para cambios solo en Python
  ./ctl.sh update selector_packs    # -u; varios separados por comas
  ./ctl.sh test                     # pruebas de selector_packs, en una copia temporal de la BD
  ./ctl.sh logs | shell | psql | status
  ./ctl.sh backup                   # copia de la BD local
  ./ctl.sh restore [carpeta] --force  # recarga una copia: borra los cambios de la BD local
  ```

- `server/prod.sh` (`history`, `inspect`, `backup`) se conecta a **producción** y pide la contraseña por terminal: lo ejecuta el usuario.
- La imagen `odoo:15.0` es amd64 y va emulada en Mac ARM. Por eso `limit_memory_soft` y `limit_memory_hard` están a 0 en `server/config/odoo.conf`: con límite, Odoo se reinicia en bucle.
- `report.url` vale `http://localhost:8069` en la BD local: sin él, los PDF salen sin estilos. Ojo: al compilar los estilos de un PDF Odoo hace `commit`, también en `odoo shell`.
- El código de Odoo está dentro del contenedor, en `/usr/lib/python3/dist-packages/odoo`. Leerlo antes de asumir comportamiento del core o de la API (es Odoo 15, no 16+).

## Interactuar con la instancia

- Navegador en `http://localhost:8071` (backend `/web`, web `/reformas/packs`).
- Sin terminal interactiva (agentes), desde `server/`:

  ```bash
  docker compose exec -T db psql -U odoo -d home-glass-dev -c "select ..."
  docker compose exec -T web odoo shell -c /etc/odoo/odoo.conf -d home-glass-dev --no-http < script.py
  ```

## Gotcha: `noupdate="1"` en los datos

- Todos los `selector_packs/data/*.xml` usan `<data noupdate="1">`. Por eso `-u` **no** reaplica precios, imágenes, atributos ni variantes ya creados.
- Los cambios sobre registros existentes van en `selector_packs/migrations/<versión>/`, subiendo la versión del manifiesto.
- Para forzar la reaplicación hay que reinicializar (`-i selector_packs`) o actualizar el registro a mano. No basta con `-u`.

## Estructura y arquitectura

- `selector_packs`: capa custom. Controller + vistas QWeb + datos + assets, y modelos en `models/`.
  - Controller único: `controller/main.py`. Web `/reformas/packs` y `/reformas/packs/<id>`; API JSON `/homeglass/selector/api` (POST, `csrf=False`) que despacha por `action` (`get_packs`, `get_pack_products`, `get_pack_categories`, `get_category_products`, `validate_selections`, `create_lead`); PDF `/print/presupuesto/<sale_order_id>`.
  - Todo va con `sudo()` y `auth='public'`: el portal es público y crea `crm.lead` + `sale.order` (no factura).
  - Los pasos del selector se definen por pack: `hg.pack` (el pack; no es un producto), `hg.step` (tipos de paso), `hg.pack.step` (paso de un pack, con orden), `hg.pack.line` (producto de un paso) y `hg.pack.concept` (servicio siempre incluido). Se editan en Ventas > Packs web. Un paso vacío no sale en la web ni suma.
  - Precio: con «Precio cerrado» (`hg.pack.fixed_price`) se suman los importes de pasos y conceptos (`hg.quote.item`); sin él, los precios de los productos. Lo calcula siempre `hg.pack._get_quote_lines()` en el servidor, y `_get_choices()` del controller valida lo que envía el navegador.
  - Opciones por pack: en `hg.pack.line` (`allowed_value_ids`, `default_value_ids`, `info_text`); no hay nada por pack en el código. `is_published` decide qué packs salen en la web; los usuarios internos ven también los no publicados.
  - Tarifa de catálogo: `hg.catalog.price` (producto, opciones que fijan el precio, importe). Si un producto tiene tarifa, lo que no está en ella no se ofrece ni se acepta en ningún pack; el precio solo se usa en los packs sin «Precio cerrado».
  - Los datos iniciales de precios y opciones están en `data/08_*.xml` a `data/14_*.xml` (los textos del presupuesto, en `11`; las tarifas, en `13`); las migraciones cargan esos mismos archivos con `convert_file(..., mode="init")`.
  - Privacidad: `hg.data.request` (solicitudes de borrado; `_find_data()` decide qué se borra y qué se conserva), `controller/privacy.py` (`/eliminar-mis-datos`) y páginas legales en `views/website_legal.xml`. Si un modelo nuevo guarda datos de clientes, añadirlo a `_find_data()`. `create_lead` exige la casilla de privacidad y `form_token`.
  - Nada debe depender de nombres de productos o atributos: están traducidos a 3 idiomas.
- `product_combo_pack`: módulo externo de Cybrosys **en retirada**. `selector_packs` ya no lo usa (spec 1.1/09). Su carpeta sigue en el repo solo hasta desinstalarlo en producción; no añadir nada que dependa de él.
- `DESIGN.md` es el sistema de diseño (MiniMax) de la web. El presupuesto y la factura usan los verdes del logo: piezas comunes en `views/report_layout.xml` y estilos en `static/src/css/report.css`. Leerlo antes de cambiar estilos.
- i18n en `selector_packs/i18n/*.po` (es/ca/en); `translate_modules = ['all']` en `odoo.conf`.

## Convenciones

- Commits en conventional commits **sin scope** (`feat:`, `fix:`, `style:`, `chore:`) o con prefijo `[ADD]`/`[FIX]`; en español.
- Docs y comentarios/plantillas en español.
- Python: estilo Odoo 15, `from odoo import ...`, `_` para traducción, 4 espacios, sin linters. Las pruebas están en `selector_packs/tests` (`./ctl.sh test` desde `server/`).

## Flujo specs-driven (obligatorio)

- Nada de código sin spec: toda feature o fix se documenta antes en `specs/<version>/NN-tema.md` y se confirma con el usuario.
- Formato de spec: Purpose / Context / Proposed change / Technical decision / Affected files / Tests / Acceptance criteria.
- Cada versión lleva `specs/<version>/00-changelog.md`. Los cambios nuevos se anotan en la versión actual; al publicar un set se sube la versión.
- Al terminar: marcar la spec como implementada/aceptada, actualizar `docs/` y anotar el commit en el changelog. `docs/` es la referencia autoritativa del estado real; `specs/` es el contrato/plan por versión.
- Histórico previo a `specs/`: `docs/changes/plan_*.md` e `informe_*.md`; se conservan como referencia.
