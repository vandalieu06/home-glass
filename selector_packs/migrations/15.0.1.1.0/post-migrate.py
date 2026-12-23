def migrate(cr, version):
    """Comprueba la migración. Un error aquí deshace toda la actualización del módulo"""
    cr.execute("SELECT 1 FROM information_schema.tables WHERE table_name = 'pack_products'")
    if not cr.fetchone():
        return

    checks = {
        'packs': ("SELECT count(*) FROM product_template WHERE is_pack AND type = 'service'",
                  "SELECT count(*) FROM hg_pack"),
        'mano de obra': ("""SELECT count(*) FROM pack_products l JOIN product_template t ON t.id = l.product_tmpl_id
                             WHERE t.is_pack AND t.type = 'service' AND l.is_labour""",
                         "SELECT count(*) FROM hg_pack_concept"),
        'fotos': ("""SELECT count(*) FROM ir_attachment a JOIN product_template t ON t.id = a.res_id
                      WHERE a.res_model = 'product.template' AND a.res_field LIKE 'image\\_%'
                        AND t.is_pack AND t.type = 'service'""",
                  "SELECT count(*) FROM ir_attachment WHERE res_model = 'hg.pack' AND res_field LIKE 'image\\_%'"),
        # Solo los que la 1.0 mostraba en la web: con XML ID nuestro. Los demás se avisan en el log
        'productos': ("""SELECT count(DISTINCT (l.product_tmpl_id, l.base_product_id)) FROM pack_products l
                           JOIN product_template t ON t.id = l.product_tmpl_id
                           JOIN ir_model_data d ON d.module = 'selector_packs' AND d.model = 'product.template'
                                               AND d.res_id = l.base_product_id
                          WHERE t.is_pack AND t.type = 'service' AND NOT coalesce(l.is_labour, false)""",
                      """SELECT count(*) FROM hg_pack_line l JOIN ir_model_data d ON d.module = 'selector_packs'
                            AND d.model = 'product.template' AND d.res_id = l.product_tmpl_id"""),
    }
    for label, (before, after) in checks.items():
        cr.execute(before)
        expected = cr.fetchone()[0]
        cr.execute(after)
        found = cr.fetchone()[0]
        if expected != found:
            raise ValueError(f'Migración de packs: había {expected} {label} y hay {found}')
