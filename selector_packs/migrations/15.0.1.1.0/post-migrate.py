from odoo import SUPERUSER_ID, api

# XML ID del producto (sin módulo) -> paso
PREFIXES = {
    'plato_': 'plato',
    'mampara_': 'mampara',
    'mueble_': 'mueble',
    'grifo_': 'grifo',
    'azulejo_': 'azulejo',
    'revestimiento_': 'azulejo',
    'inodoro_': 'sanitario',
}

# Productos creados a mano: mismas palabras que usaba el selector hasta la versión 1.0
WORDS = [
    ('plato', 'plato'),
    ('mampara', 'mampara'),
    ('grifo', 'grifo'),
    ('columna', 'grifo'),
    ('azulejo', 'azulejo'),
    ('revestimiento', 'azulejo'),
    ('mueble', 'mueble'),
    ('inodoro', 'sanitario'),
    ('sanitario', 'sanitario'),
]
STEPS = ['plato', 'azulejo', 'mampara', 'mueble', 'grifo', 'sanitario']


def _step_key(product):
    xml_name = (product.get_external_id().get(product.id) or '').split('.')[-1]
    name = (product.with_context(lang='es_ES').name or '').lower()
    return (next((key for prefix, key in PREFIXES.items() if xml_name.startswith(prefix)), None)
            or next((key for word, key in WORDS if word in name), None))


def migrate(cr, version):
    """Reparte en pasos los productos de los packs web que ya existen"""
    env = api.Environment(cr, SUPERUSER_ID, {'active_test': False})
    steps = {key: env.ref(f'selector_packs.step_{key}') for key in STEPS}

    packs = env['product.template'].search([('is_pack', '=', True), ('type', '=', 'service')])
    for pack in packs:
        pack_steps = {s.step_id: s for s in pack.hg_pack_step_ids}
        for index, key in enumerate(STEPS):
            if steps[key] not in pack_steps:
                pack_steps[steps[key]] = env['hg.pack.step'].create({
                    'pack_id': pack.id, 'step_id': steps[key].id, 'sequence': (index + 1) * 10,
                })
        seen = pack.hg_pack_step_ids.mapped('line_ids.base_product_id')
        lines = env['pack.products'].search([
            ('product_tmpl_id', '=', pack.id), ('is_labour', '=', False), ('hg_pack_step_id', '=', False),
        ], order='id')
        for line in lines:
            key = _step_key(line.base_product_id)
            if key and line.base_product_id not in seen:
                line.hg_pack_step_id = pack_steps[steps[key]]
                seen |= line.base_product_id

    # Los packs se editan ahora en «Packs web»: -u no debe pisarlos
    env['ir.model.data'].search([
        ('module', '=', 'selector_packs'), ('name', '=like', 'pack\\_reforma\\_%'),
    ]).write({'noupdate': True})
