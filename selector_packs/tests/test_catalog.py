from odoo.exceptions import ValidationError
from odoo.tests import tagged

from .common import SelectorCase

PREMIUM = 'pack_reforma_integral_premium'

# Producto, opciones elegidas y precio sin IVA del catálogo
CATALOG = [
    ('plato_nature', ['attr_ancho_plato_70', 'attr_largo_plato_160'], 344),
    ('plato_neo', ['attr_ancho_plato_100', 'attr_largo_plato_200'], 662),
    ('mampara_a20', ['attr_vidrio_decorado', 'attr_medida_mampara_180'], 472),
    ('mampara_o10', ['attr_vidrio_transparente', 'attr_medida_mampara_70_a_72'], 311),
    ('mueble_sansa', ['attr_modelo_mueble_set_80_2c', 'attr_tipo_mueble_conjunto_completo'], 418),
    ('mueble_bassi', ['attr_modelo_mueble_set_50_1p_izq', 'attr_acabado_arena_mate', 'attr_tipo_mueble_mas_encimera'], 276),
]
# Lo que el catálogo no fabrica
MISSING = [
    ('plato_nature', ['attr_ancho_plato_85', 'attr_largo_plato_70']),
    ('mampara_g01', ['attr_vidrio_decorado', 'attr_medida_mampara_110']),
    ('mueble_sansa', ['attr_modelo_mueble_set_80_2c', 'attr_acabado_gris_mate', 'attr_tipo_mueble_conjunto_completo']),
    ('mueble_dai', ['attr_modelo_mueble_set_60_2c', 'attr_acabado_blanco_brillo', 'attr_tipo_mueble_conjunto_premium']),
]


@tagged('post_install', '-at_install')
class TestCatalog(SelectorCase):

    def setUp(self):
        super().setUp()
        self.premium = self._ref(PREMIUM)
        tax = self.env['account.tax'].create({'name': 'Prueba 21%', 'amount': 21, 'type_tax_use': 'sale'})
        self.premium.concept_ids.tax_id = tax
        self.premium.step_ids.tax_id = tax

    def _ref(self, name):
        return self.env.ref(f'selector_packs.{name}')

    def _pick(self, pack, choice, product_name, values):
        """Cambia en `choice` el producto de su paso y esas opciones"""
        template, values = self._ref(product_name), self.env['product.attribute.value'].union(*map(self._ref, values))
        line = pack.step_ids.line_ids.filtered(lambda l: l.product_tmpl_id == template)
        selection = {str(a.attribute_id.id): a.value_ids[0].id for a in template.attribute_line_ids}
        selection.update({str(v.attribute_id.id): v.id for v in values})
        return {
            'selected_product': dict(choice['selected_product'], **{str(line.pack_step_id.step_id.id): template.id}),
            'selections': dict(choice['selections'], **{str(template.id): selection}),
        }

    def test_catalog_price_reaches_the_quote(self):
        base = self._choose(self.premium)
        for index, (product_name, values, price) in enumerate(CATALOG):
            choice = self._pick(self.premium, base, product_name, values)
            order = self._order(self._create_lead(self.premium, choice, email=f'hg-test-{index}@example.com'))
            line = order.order_line.filtered(lambda l: l.product_id.product_tmpl_id == self._ref(product_name))
            self.assertEqual(line.price_unit, price, product_name)
            quote = self._api('validate_selections', pack_id=self.premium.id, **choice)
            self.assertAlmostEqual(quote['amount_total'], order.amount_total, 2, product_name)

    def test_what_is_not_made_is_rejected_and_not_offered(self):
        base = self._choose(self.premium)
        products = {p['base_product_id']: p for step in self._api('get_pack_categories', pack_id=self.premium.id)
                    for p in self._api('get_category_products', pack_id=self.premium.id, category_key=step['key'])}
        for product_name, values in MISSING:
            choice = self._pick(self.premium, base, product_name, values)
            self.assertIn('error', self._create_lead(self.premium, choice), product_name)
            ids = {self._ref(v).id for v in values}
            product = products[self._ref(product_name).id]
            offered = {value['id'] for attribute in product['attributes'] for value in attribute['values']}
            in_catalog = any(set(row['values']) <= ids for row in product['catalog'])
            self.assertFalse(ids <= offered and in_catalog, product_name)
        # También en los de precio cerrado, que no reciben los precios de catálogo
        basic = self._ref('pack_reforma_basic')
        choice = self._pick(basic, self._choose(basic), *MISSING[0])
        self.assertIn('error', self._api('validate_selections', pack_id=basic.id, **choice))
        plate = basic.step_ids[0].step_id
        rows = self._api('get_category_products', pack_id=basic.id, category_key=str(plate.id))[0]['catalog']
        self.assertTrue(rows)
        self.assertFalse([row for row in rows if 'price' in row])

    def test_agreed_example(self):
        choice = self._choose(self.premium)
        for product_name, values in (
            ('plato_nature', ['attr_ancho_plato_70', 'attr_largo_plato_180']),
            ('mampara_a40', ['attr_vidrio_transparente', 'attr_medida_mampara_180']),
            ('mueble_sansa', ['attr_modelo_mueble_set_80_2c', 'attr_acabado_blanco_brillo',
                              'attr_tipo_mueble_conjunto_completo']),
        ):
            choice = self._pick(self.premium, choice, product_name, values)
        order = self._order(self._create_lead(self.premium, choice))
        self.assertAlmostEqual(order.amount_untaxed, 5569.90, 2)
        self.assertAlmostEqual(order.amount_total, 6739.58, 2)
        # El azulejo va dentro de «Materiales varios», sin línea propia
        self.assertNotIn(self._ref('azulejo_a_elegir'), order.order_line.product_id.product_tmpl_id)

    def test_every_product_with_options_has_catalog_prices(self):
        self.assertEqual(len(self._ref(f'{PREMIUM}_step_mampara').line_ids), 28)
        self.assertEqual(len(self._ref(f'{PREMIUM}_step_mueble').line_ids), 28)
        for line in self.premium.step_ids.line_ids:
            has_catalog = bool(line.product_tmpl_id.attribute_line_ids)
            self.assertEqual(bool(line._get_catalog_prices()), has_catalog, line.product_tmpl_id.name)

    def test_wrong_catalog_rows_are_rejected(self):
        plate = self._ref('plato_nature')
        width, length = self._ref('attr_ancho_plato_70'), self._ref('attr_largo_plato_160')
        for values, price in (
            (width | length, 1),                                  # repetida
            (width | self._ref('attr_ancho_plato_80'), 1),        # dos anchos
            (self._ref('attr_vidrio_decorado'), 1),               # de otro producto
            (self.env['product.attribute.value'], 1),             # sin opciones
        ):
            with self.assertRaises(ValidationError), self.cr.savepoint():
                self.env['hg.catalog.price'].create({
                    'product_tmpl_id': plate.id, 'value_ids': [(6, 0, values.ids)], 'price': price})
