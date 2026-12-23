"""De product_combo_pack a los modelos propios (hg.pack y compañía).

Se hace en SQL antes de cargar los datos XML, para que estos encuentren ya los registros
y no los dupliquen. Packs y líneas conservan su id: las direcciones /reformas/packs/<id>
no cambian. Las tablas antiguas no se borran.
"""
import logging

_logger = logging.getLogger(__name__)

# (clave, nombre, prefijos del XML ID del producto, palabras del nombre en español).
# Las palabras son para productos creados a mano: las mismas que usaba el selector en la 1.0
STEPS = [
    ('plato', 'Plato de Ducha', ('plato_',), ('plato',)),
    ('azulejo', 'Azulejos', ('azulejo_', 'revestimiento_'), ('azulejo', 'revestimiento')),
    ('mampara', 'Mampara', ('mampara_',), ('mampara',)),
    ('mueble', 'Mueble de Baño', ('mueble_',), ('mueble',)),
    ('grifo', 'Grifo', ('grifo_',), ('grifo', 'columna')),
    ('sanitario', 'Sanitario', ('inodoro_',), ('inodoro', 'sanitario')),
]
# Orden en que la 1.0 buscaba las palabras: «Mueble lavabo con columna» era un grifo
WORDS_ORDER = ['plato', 'mampara', 'grifo', 'azulejo', 'mueble', 'sanitario']

TABLES = """
    CREATE TABLE hg_step (
        id serial PRIMARY KEY, name varchar NOT NULL, sequence integer, active boolean);
    CREATE TABLE hg_pack (
        id serial PRIMARY KEY, name varchar NOT NULL, description text, sequence integer, active boolean);
    CREATE TABLE hg_pack_step (
        id serial PRIMARY KEY, pack_id integer NOT NULL, step_id integer NOT NULL, sequence integer);
    CREATE TABLE hg_pack_line (
        id serial PRIMARY KEY, pack_step_id integer NOT NULL, pack_id integer, product_tmpl_id integer NOT NULL);
    CREATE TABLE hg_pack_concept (
        id serial PRIMARY KEY, pack_id integer NOT NULL, sequence integer,
        product_tmpl_id integer NOT NULL, quantity integer NOT NULL);
"""


def _step_key(xml_name, name):
    for key, _label, prefixes, _words in STEPS:
        if (xml_name or '').startswith(prefixes):
            return key
    words = {key: step_words for key, _label, _prefixes, step_words in STEPS}
    return next((key for key in WORDS_ORDER if any(w in (name or '').lower() for w in words[key])), None)


def _add_xml_id(cr, name, model, res_id):
    cr.execute("""
        INSERT INTO ir_model_data (module, name, model, res_id, noupdate)
        VALUES ('selector_packs', %s, %s, %s, true)
    """, (name, model, res_id))


def migrate(cr, version):
    cr.execute("SELECT 1 FROM information_schema.columns WHERE table_name='product_template' AND column_name='is_pack'")
    if not cr.fetchone():
        return
    cr.execute(TABLES)

    # Tipos de paso
    step_ids = {}
    for index, (key, label, _prefixes, _words) in enumerate(STEPS):
        cr.execute("INSERT INTO hg_step (name, sequence, active) VALUES (%s, %s, true) RETURNING id",
                   (label, (index + 1) * 10))
        step_ids[key] = cr.fetchone()[0]
        _add_xml_id(cr, f'step_{key}', 'hg.step', step_ids[key])

    # Packs, con sus traducciones y fotos
    cr.execute("""
        INSERT INTO hg_pack (id, name, description, sequence, active)
        SELECT id, name, description_sale,
               10 * row_number() OVER (ORDER BY coalesce(sequence, 1), id), coalesce(active, false)
          FROM product_template WHERE is_pack AND type = 'service'
    """)
    cr.execute("""
        INSERT INTO ir_translation (name, res_id, lang, type, src, value, module, state)
        SELECT CASE t.name WHEN 'product.template,name' THEN 'hg.pack,name' ELSE 'hg.pack,description' END,
               t.res_id, t.lang, t.type, t.src, t.value, t.module, t.state
          FROM ir_translation t JOIN hg_pack p ON p.id = t.res_id
         WHERE t.type = 'model' AND t.name IN ('product.template,name', 'product.template,description_sale')
    """)
    cr.execute("""
        INSERT INTO ir_attachment (name, res_model, res_field, res_id, company_id, type, public, db_datas, store_fname,
                                   file_size, checksum, mimetype, create_uid, create_date, write_uid, write_date)
        SELECT a.name, 'hg.pack', a.res_field, a.res_id, a.company_id, a.type, a.public, a.db_datas, a.store_fname,
               a.file_size, a.checksum, a.mimetype, a.create_uid, a.create_date, a.write_uid, a.write_date
          FROM ir_attachment a JOIN hg_pack p ON p.id = a.res_id
         WHERE a.res_model = 'product.template' AND a.res_field LIKE 'image\\_%'
    """)

    # Pasos de cada pack
    cr.execute("""
        SELECT p.id, d.name FROM hg_pack p LEFT JOIN ir_model_data d
            ON d.module = 'selector_packs' AND d.model = 'product.template' AND d.res_id = p.id
    """)
    pack_step_ids = {}
    for pack_id, xml_name in cr.fetchall():
        for index, (key, *_rest) in enumerate(STEPS):
            cr.execute("INSERT INTO hg_pack_step (pack_id, step_id, sequence) VALUES (%s, %s, %s) RETURNING id",
                       (pack_id, step_ids[key], (index + 1) * 10))
            pack_step_ids[pack_id, key] = cr.fetchone()[0]
            if xml_name:
                _add_xml_id(cr, f'{xml_name}_step_{key}', 'hg.pack.step', pack_step_ids[pack_id, key])

    # Productos y mano de obra
    cr.execute("""
        SELECT l.id, l.product_tmpl_id, l.base_product_id, coalesce(l.is_labour, false), greatest(l.quantity, 1),
               d.name, coalesce(tr.value, t.name)
          FROM pack_products l
          JOIN hg_pack p ON p.id = l.product_tmpl_id
          JOIN product_template t ON t.id = l.base_product_id
          LEFT JOIN ir_model_data d
            ON d.module = 'selector_packs' AND d.model = 'product.template' AND d.res_id = t.id
          LEFT JOIN ir_translation tr
            ON tr.type = 'model' AND tr.name = 'product.template,name' AND tr.lang = 'es_ES' AND tr.res_id = t.id
               AND tr.value <> ''
         ORDER BY l.id
    """)
    seen = set()
    for line_id, pack_id, product_id, is_labour, quantity, xml_name, name in cr.fetchall():
        if is_labour:
            cr.execute("""INSERT INTO hg_pack_concept (id, pack_id, sequence, product_tmpl_id, quantity)
                          VALUES (%s, %s, 10, %s, %s)""", (line_id, pack_id, product_id, quantity))
            continue
        key = _step_key(xml_name, name)
        if not key or (pack_id, product_id) in seen:
            _logger.warning('Pack %s: «%s» no se migra (%s)', pack_id, name, 'repetido' if key else 'no salía en la web')
            continue
        seen.add((pack_id, product_id))
        cr.execute("INSERT INTO hg_pack_line (id, pack_step_id, pack_id, product_tmpl_id) VALUES (%s, %s, %s, %s)",
                   (line_id, pack_step_ids[pack_id, key], pack_id, product_id))

    # Los XML ID pasan a los registros nuevos, que tienen el mismo id
    for model, table, old_model in (
        ('hg.pack', 'hg_pack', 'product.template'),
        ('hg.pack.line', 'hg_pack_line', 'pack.products'),
        ('hg.pack.concept', 'hg_pack_concept', 'pack.products'),
    ):
        cr.execute(f"""
            UPDATE ir_model_data SET model = %s, noupdate = true
             WHERE module = 'selector_packs' AND model = %s AND res_id IN (SELECT id FROM {table})
        """, (model, old_model))
        cr.execute(f"SELECT setval('{table}_id_seq', (SELECT coalesce(max(id), 1) FROM {table}))")

    # Los productos antiguos se archivan, no se borran
    cr.execute("UPDATE product_template SET active = false WHERE id IN (SELECT id FROM hg_pack)")
    cr.execute("UPDATE product_product SET active = false WHERE product_tmpl_id IN (SELECT id FROM hg_pack)")
