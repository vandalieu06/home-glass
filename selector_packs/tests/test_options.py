from odoo.exceptions import ValidationError
from odoo.tests import tagged

from .common import SelectorCase, create_user

GLASS = {'attr_vidrio_mampara': ['attr_vidrio_transparente']}
SCREEN_COLORS = ['attr_color_mampara_blanco', 'attr_color_mampara_negro', 'attr_color_mampara_aluminio_brillo']
PLATE_COLORS = ['attr_color_plato_blanco', 'attr_color_plato_gris_perla', 'attr_color_plato_grafito']

# Lo acordado (spec 1.1/04): {pack: {producto: {atributo: valores}}}. Solo atributos restringidos
AGREED = {
    'pack_reforma_basic': {
        'plato_nature': {'attr_color_plato': PLATE_COLORS[:1]},
        'revestimiento_30x90_brillo': {},
        'revestimiento_30x90_mate': {},
        'mampara_a20': dict(GLASS, attr_color_mampara=SCREEN_COLORS[:1]),
    },
    'pack_reforma_basic_plus': {
        'plato_nature': {'attr_color_plato': PLATE_COLORS},
        'azulejo_a_elegir': {},
        'mampara_a20': dict(GLASS, attr_color_mampara=SCREEN_COLORS),
        'grifo_star': {},
    },
    'pack_reforma_premium': {
        'plato_nature': {'attr_color_plato': PLATE_COLORS[:1]},
        'azulejo_30x60_brillo': {}, 'azulejo_30x60_mate': {},
        'revestimiento_30x90_brillo': {}, 'revestimiento_30x90_mate': {},
        'mampara_a20': dict(GLASS, attr_color_mampara=SCREEN_COLORS[:1]),
        'grifo_star': {},
    },
    'pack_reforma_premium_plus': {
        'plato_nature': {'attr_color_plato': PLATE_COLORS},
        'azulejo_a_elegir': {},
        'mampara_a20': dict(GLASS, attr_color_mampara=SCREEN_COLORS),
        'grifo_star': {},
    },
    'pack_reforma_integral_basic': {
        'plato_nature': {'attr_color_plato': PLATE_COLORS},
        'azulejo_a_elegir': {},
        'mampara_a40': dict(GLASS, attr_color_mampara=SCREEN_COLORS),
        'mueble_sansa': {
            'attr_modelo_mueble': ['attr_modelo_mueble_set_80_2c'],
            'attr_tipo_mueble': ['attr_tipo_mueble_conjunto_completo'],
            'attr_acabado_mueble': ['attr_acabado_blanco_brillo', 'attr_acabado_gris_arenado',
                                    'attr_acabado_roble_colonial', 'attr_acabado_nogal_arenado'],
        },
        'grifo_kappa': {}, 'grifo_kappa_micro': {}, 'grifo_kappa_redonda': {},
        'inodoro_sanitario': {},
    },
}


@tagged('post_install', '-at_install')
class TestOptions(SelectorCase):

    def _ref(self, name):
        return self.env.ref(f'selector_packs.{name}')

    def _products(self, pack, **params):
        """{id de producto: datos que recibe la web}"""
        return {
            product['base_product_id']: product
            for step in self._api('get_pack_categories', pack_id=pack.id)
            for product in self._api('get_category_products', pack_id=pack.id, category_key=step['key'], **params)
        }

    def test_each_pack_offers_exactly_what_was_agreed(self):
        for pack_name, products in AGREED.items():
            offered = self._products(self._ref(pack_name))
            self.assertEqual(set(offered), {self._ref(p).id for p in products}, pack_name)
            for product_name, restricted in products.items():
                template = self._ref(product_name)
                restricted = {self._ref(a).id: {self._ref(v).id for v in values} for a, values in restricted.items()}
                attributes = {a['id']: {v['id'] for v in a['values']} for a in offered[template.id]['attributes']}
                expected = {
                    line.attribute_id.id: restricted.get(line.attribute_id.id, set(line.value_ids.ids))
                    for line in template.attribute_line_ids}
                self.assertEqual(attributes, expected, f'{pack_name}: {product_name}')

    def test_changing_options_is_reflected_and_enforced(self):
        line = self.pack.step_ids[0].line_ids
        color = self._ref('attr_color_plato')
        white, graphite = self._ref('attr_color_plato_blanco'), self._ref('attr_color_plato_grafito')
        old_choice = self._choose(self.pack)
        old_choice['selections'][str(line.product_tmpl_id.id)][str(color.id)] = white.id
        self.assertNotIn('error', self._create_lead(choice=old_choice))
        line.write({'allowed_value_ids': [(6, 0, graphite.ids)], 'default_value_ids': [(6, 0, graphite.ids)]})
        product = self._products(self.pack)[line.product_tmpl_id.id]
        values = next(a['values'] for a in product['attributes'] if a['id'] == color.id)
        self.assertEqual([v['id'] for v in values], graphite.ids)
        self.assertEqual(product['preselected_values'], {str(color.id): graphite.id})
        self.assertIn('error', self._create_lead(choice=old_choice))

    def test_wrong_options_are_rejected(self):
        line = self.pack.step_ids[0].line_ids
        white, graphite = self._ref('attr_color_plato_blanco'), self._ref('attr_color_plato_grafito')
        for values in (
            {'allowed_value_ids': [(6, 0, self._ref('attr_vidrio_transparente').ids)]},
            {'default_value_ids': [(6, 0, (white | graphite).ids)]},
            {'allowed_value_ids': [(6, 0, white.ids)], 'default_value_ids': [(6, 0, graphite.ids)]},
        ):
            with self.assertRaises(ValidationError), self.cr.savepoint():
                line.write(values)

    def test_pack_names_only_in_fixed_price_packs(self):
        template, value = self._ref('plato_nature'), self._ref('attr_color_plato_gris_perla')
        value.with_context(lang='en_US').hg_pack_label = 'Pack name'

        def names():
            product = self._products(self.pack, lang='en_US')[template.id]
            return [v['name'] for a in product['attributes'] for v in a['values'] if v['id'] == value.id]

        self.assertNotEqual(names(), ['Pack name'])
        self.pack.fixed_price = True
        self.assertEqual(names(), ['Pack name'])

    def test_copy_keeps_options_and_is_not_published(self):
        pack = self._ref('pack_reforma_basic')
        copy = pack.copy()
        for old, new in zip(pack.step_ids.line_ids, copy.step_ids.line_ids):
            self.assertEqual(
                (new.product_tmpl_id, new.allowed_value_ids, new.default_value_ids, new.info_text),
                (old.product_tmpl_id, old.allowed_value_ids, old.default_value_ids, old.info_text))
        self.assertFalse(copy.is_published)

    def test_unpublished_pack_is_only_visible_to_internal_users(self):
        url = f'/reformas/packs/{self.pack.id}'
        choice = self._choose(self.pack)
        self.assertIn(url, self.url_open('/reformas/packs').text)
        self.pack.is_published = False
        self.assertNotIn(url, self.url_open('/reformas/packs').text)
        self.assertNotIn('hg-selector-wrapper', self.url_open(url).text)
        self.assertEqual(self.url_open(f'/homeglass/pack/{self.pack.id}/image/image_512').status_code, 404)
        self.assertIn('error', self._create_lead(choice=choice))

        create_user(self.env, 'hg_responsable', 'sales_team.group_sale_manager')
        self.authenticate('hg_responsable', 'hg_responsable')
        self.assertIn('hg-selector-wrapper', self.url_open(url).text)
        self.assertNotIn(url, self.url_open('/reformas/packs').text)

    def test_tile_to_be_chosen_later_is_only_informative(self):
        for pack_name in ('pack_reforma_basic_plus', 'pack_reforma_premium_plus', 'pack_reforma_integral_basic'):
            pack, tile = self._ref(pack_name), self._ref('azulejo_a_elegir')
            product = self._products(pack)[tile.id]
            self.assertTrue(product['info_text'])
            self.assertFalse(product['attributes'])
            text = '\n'.join(self._order(self._create_lead(pack)).order_line.mapped('name'))
            self.assertIn('25 €/m²', text)

    def test_packs_are_listed_in_the_agreed_order(self):
        names = ('basic', 'basic_plus', 'premium', 'premium_plus', 'integral_basic', 'integral_premium')
        packs = [self._ref(f'pack_reforma_{name}').id for name in names]
        listed = [p['id'] for p in self._api('get_packs')['packs']]
        self.assertEqual([i for i in listed if i in packs], packs)
