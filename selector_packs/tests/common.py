from odoo.tests import new_test_user


def create_pack(env, name='Pack de prueba'):
    """Pack con dos pasos con productos (el segundo, con dos), el resto vacíos y un concepto fijo"""
    pack = env['hg.pack'].create({'name': name})
    plato, azulejo = pack.step_ids[:2]
    plato.line_ids = [(0, 0, {'product_tmpl_id': env.ref('selector_packs.plato_nature').id})]
    azulejo.line_ids = [
        (0, 0, {'product_tmpl_id': env.ref('selector_packs.azulejo_30x60_brillo').id}),
        (0, 0, {'product_tmpl_id': env.ref('selector_packs.azulejo_30x60_mate').id}),
    ]
    pack.concept_ids = [(0, 0, {'product_tmpl_id': env.ref('selector_packs.mano_obra_reforma_basica').id})]
    return pack


def create_user(env, login, group):
    return new_test_user(env, login=login, password=login, groups=group)
