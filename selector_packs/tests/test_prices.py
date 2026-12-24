from odoo.tests import tagged

from .common import SelectorCase

# Base, IVA y total acordados con la clienta (spec 1.1/03)
AMOUNTS = {
    'pack_reforma_basic': (1494.00, 224.64, 1718.64),
    'pack_reforma_basic_plus': (1883.20, 395.47, 2278.67),
    'pack_reforma_premium': (2458.00, 516.18, 2974.18),
    'pack_reforma_premium_plus': (2458.20, 516.22, 2974.42),
    'pack_reforma_integral_basic': (5503.40, 1155.71, 6659.11),
}


@tagged('post_install', '-at_install')
class TestPrices(SelectorCase):

    def setUp(self):
        super().setUp()
        self.tax_10, self.tax_21 = self.env['account.tax'].create([
            {'name': f'Prueba {rate}%', 'amount': rate, 'type_tax_use': 'sale'} for rate in (10, 21)])

    def _fixed_pack(self, name):
        """Pack real, con impuestos propios para no depender del plan contable instalado"""
        pack = self.env.ref(f'selector_packs.{name}')
        pack.concept_ids.tax_id = self.tax_21
        pack.step_ids.tax_id = self.tax_21
        if name == 'pack_reforma_basic':
            pack.concept_ids.tax_id = self.tax_10
        return pack

    def _amounts(self, record):
        return tuple(round(record[f], 2) for f in ('amount_untaxed', 'amount_tax', 'amount_total'))

    def test_fixed_packs_match_agreed_amounts_everywhere(self):
        for name, expected in AMOUNTS.items():
            pack = self._fixed_pack(name)
            self.assertEqual(self._amounts(pack), expected, f'{name}: backoffice')
            for index in (0, -1):
                choice = self._choose(pack, index)
                quote = self._api('validate_selections', pack_id=pack.id, **choice)
                self.assertEqual(self._amounts(quote), expected, f'{name}: web')
                order = self._order(self._create_lead(pack, choice, email=f'hg-test-{name}@example.com'))
                self.assertEqual(self._amounts(order), expected, f'{name}: pedido')

    def test_invoice_keeps_every_line_and_the_total(self):
        pack = self._fixed_pack('pack_reforma_integral_basic')
        order = self._order(self._create_lead(pack))
        order.action_confirm()
        invoice = order._create_invoices()
        self.assertEqual(invoice.invoice_line_ids.mapped('name'), order.order_line.mapped('name'))
        self.assertEqual(self._amounts(invoice), AMOUNTS['pack_reforma_integral_basic'])

    def test_line_text_includes_the_choice(self):
        choice = dict(self._choose(self.pack), lang='en_US')
        step = self.pack.step_ids[0].with_context(lang='en_US')
        step.write({'quote_title': 'Plato de ducha', 'quote_reference': 'REF1'})
        line = self._order(self._create_lead(choice=choice)).order_line.filtered(
            lambda l: l.product_id.product_tmpl_id == step.line_ids.product_tmpl_id)
        self.assertTrue(line.name.startswith('Plato de ducha (REF1)\n'))
        for value in line.with_context(lang='en_US').product_id.product_template_attribute_value_ids:
            self.assertIn(f'{value.attribute_id.name}: {value.name}', line.name)

    def test_step_included_in_a_concept_has_no_own_line(self):
        pack = self._fixed_pack('pack_reforma_basic')
        concept = self.env.ref('selector_packs.pack_reforma_basic_materiales')
        concept.with_context(lang='en_US').quote_description = 'Primer renglón\nSegundo renglón'
        step = self.env.ref('selector_packs.pack_reforma_basic_step_azulejo')
        self.assertEqual(step.included_concept_id, concept)
        order = self._order(self._create_lead(pack, dict(self._choose(pack), lang='en_US')))
        tile = step.line_ids.product_tmpl_id
        self.assertFalse(order.order_line.product_id.product_tmpl_id & tile)
        text = order.order_line.filtered(lambda l: l.product_id.product_tmpl_id == concept.product_tmpl_id).name
        self.assertEqual(len(text.split('\n')), 4)
        self.assertIn('30x90', text.split('\n')[1])
        self.assertEqual(self._amounts(order), AMOUNTS['pack_reforma_basic'])
        # Su importe no cuenta mientras esté incluido, y sí al quitarlo
        step.amount = 100
        self.assertEqual(self._amounts(pack), AMOUNTS['pack_reforma_basic'])
        step.included_concept_id = False
        self.assertAlmostEqual(pack.amount_untaxed, AMOUNTS['pack_reforma_basic'][0] + 100, 2)

    def test_price_sent_by_the_browser_is_ignored(self):
        pack = self._fixed_pack('pack_reforma_basic')
        pack.concept_ids[0].amount += 100
        choice = dict(self._choose(pack), price=1, amount_total=1)
        order = self._order(self._create_lead(pack, choice))
        self.assertAlmostEqual(order.amount_untaxed, AMOUNTS['pack_reforma_basic'][0] + 100, 2)

    def test_invalid_choices_create_nothing(self):
        pack = self.env.ref('selector_packs.pack_reforma_basic')
        good = self._choose(pack)
        step, product = next(iter(good['selected_product'].items()))
        attribute = next(iter(good['selections'][str(product)]))
        foreign = self.env.ref('selector_packs.grifo_kappa').id
        blocked = self.env.ref('selector_packs.attr_color_plato_grafito')

        def with_value(attribute_id, value):
            selections = dict(good['selections'])
            selections[str(product)] = dict(selections[str(product)], **{str(attribute_id): value})
            return dict(good, selections=selections)

        bad = {
            'nada elegido': {'selected_product': {}, 'selections': {}},
            'paso sin completar': dict(good, selected_product={
                k: v for k, v in good['selected_product'].items() if k != step}),
            'producto de otro pack': dict(good, selected_product=dict(good['selected_product'], **{step: foreign})),
            'opción sin elegir': with_value(attribute, ''),
            'opción de otro atributo': with_value(attribute, 99999999),
            'color no permitido en el pack': with_value(blocked.attribute_id.id, blocked.id),
            'datos con otro formato': {'selected_product': [1], 'selections': 'x'},
        }
        counts = [self.env[m].search_count([]) for m in ('crm.lead', 'sale.order', 'res.partner')]
        for label, choice in bad.items():
            self.assertIn('error', self._create_lead(pack, choice), label)
            self.assertIn('error', self._api('validate_selections', pack_id=pack.id, **choice), label)
        self.assertEqual(
            [self.env[m].search_count([]) for m in ('crm.lead', 'sale.order', 'res.partner')], counts)
