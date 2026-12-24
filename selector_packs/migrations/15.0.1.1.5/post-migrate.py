from odoo import SUPERUSER_ID, api
from odoo.tools import convert_file

# Dejan de ofrecerse en Integral PREMIUM: STAR, los azulejos sueltos y tres muebles por aclarar con el catálogo
REMOVED = ('grifo_star', 'azulejo_30x60_brillo', 'azulejo_30x60_mate', 'revestimiento_30x90_brillo',
           'revestimiento_30x90_mate', 'mueble_logika_encimera', 'mueble_econic', 'mueble_econic_encimera')


def migrate(cr, version):
    """Carga opciones y tarifas de catálogo en productos y packs que ya existen"""
    env = api.Environment(cr, SUPERUSER_ID, {})
    pack = env.ref('selector_packs.pack_reforma_integral_premium', raise_if_not_found=False)
    if pack:
        products = env['product.template'].union(*[
            env.ref(f'selector_packs.{name}', raise_if_not_found=False) or env['product.template'] for name in REMOVED])
        pack.step_ids.line_ids.filtered(lambda line: line.product_tmpl_id in products).unlink()

    for name in ('12_opciones_catalogo', '13_tarifas_catalogo', '14_integral_premium'):
        convert_file(cr, 'selector_packs', f'data/{name}.xml', {}, mode='init', noupdate=True, kind='data')
