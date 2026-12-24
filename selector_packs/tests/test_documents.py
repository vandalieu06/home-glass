from odoo.tests import tagged

from .common import SelectorCase

FIXED_PACKS = ('basic', 'basic_plus', 'premium', 'premium_plus', 'integral_basic')


@tagged('post_install', '-at_install')
class TestDocuments(SelectorCase):

    def _quote_html(self, order):
        report = self.env.ref('selector_packs.action_report_presupuesto')
        return report._render_qweb_html(order.ids)[0].decode()

    def _invoice_html(self, move):
        return self.env.ref('account.account_invoices')._render_qweb_html(move.ids)[0].decode()

    def _create_move(self, move_type):
        return self.env['account.move'].create({
            'move_type': move_type,
            'partner_id': self.env['res.partner'].create({'name': 'Contacto de prueba'}).id,
            'invoice_date': '2026-01-01',
            'invoice_line_ids': [(0, 0, {'name': 'Título\nDetalle', 'price_unit': 100})],
        })

    def test_fixed_pack_card_shows_the_quote_total(self):
        for name in FIXED_PACKS:
            pack = self.env.ref(f'selector_packs.pack_reforma_{name}')
            self.assertEqual(pack._get_web_price(), pack.amount_total)
        page = self.url_open('/reformas/packs', timeout=60).text  # la primera carga compila los estilos
        self.assertIn('hg-pack-price', page)

    def test_open_price_card_shows_the_cheapest_choice(self):
        template = self.env['product.template'].create({'name': 'Plato de prueba', 'list_price': 100})
        attribute = self.env['product.attribute'].create({
            'name': 'Medida', 'value_ids': [(0, 0, {'name': n}) for n in ('S', 'M', 'L')]})
        template.attribute_line_ids = [(0, 0, {
            'attribute_id': attribute.id, 'value_ids': [(6, 0, attribute.value_ids.ids)]})]
        for value, extra in zip(template.attribute_line_ids.product_template_value_ids, (0, 10, 20)):
            value.price_extra = extra
        small, medium, large = template.product_variant_ids
        step = self.pack.step_ids[0]
        step.line_ids = [(5, 0, 0), (0, 0, {'product_tmpl_id': template.id})]
        self.assertEqual(step.line_ids._get_cheapest_variant(), small)
        small.active = False
        self.assertEqual(step.line_ids._get_cheapest_variant(), medium)
        step.line_ids.allowed_value_ids = attribute.value_ids[2]
        self.assertEqual(step.line_ids._get_cheapest_variant(), large)

        total = self._order(self._create_lead(choice=self._choose(self.pack))).amount_total
        self.assertAlmostEqual(self.pack._get_web_price(), total, 2)

    def test_every_fixed_pack_line_has_its_text(self):
        for name in FIXED_PACKS:
            pack = self.env.ref(f'selector_packs.pack_reforma_{name}')
            own_line = pack._get_visible_steps().filtered(lambda s: not s.included_concept_id)
            for item in [*pack.concept_ids, *own_line]:
                self.assertTrue(item.quote_title and item.quote_description, f'{name}: {item}')

    def test_quote_document(self):
        order = self._order(self._create_lead(self.env.ref('selector_packs.pack_reforma_basic_plus')))
        order.partner_id.lang = 'es_ES' if self.env['res.lang']._lang_get('es_ES') else 'en_US'
        company = order.company_id
        company.partner_id.bank_ids.unlink()
        company.hg_quote_legal = False
        html = self._quote_html(order)
        self.assertIn('hg-doc', html)
        self.assertIn(order.name, html)
        self.assertIn('18%', html.replace(' ', '').replace('\n', '').replace('</span>', '').replace('<span>', ''))
        self.assertIn('hg-reduced-vat', html)
        self.assertNotIn('hg-bank', html)
        self.assertNotIn('hg-legal', html)
        self.assertNotIn(order.origin, html)
        self.assertNotIn('Public user', html)

        self.env['res.partner.bank'].create({'acc_number': 'CUENTA-1', 'partner_id': company.partner_id.id})
        company.hg_quote_legal = 'Aviso de prueba'
        html = self._quote_html(order)
        self.assertIn('CUENTA-1', html)
        self.assertIn('Aviso de prueba', html)

    def test_web_quote_has_a_real_salesperson(self):
        result = self._create_lead()
        lead = self.env['crm.lead'].browse(result['lead_id'])
        self.assertEqual(self._order(result).user_id, lead.user_id)

    def test_customer_invoices_share_the_design_and_vendor_bills_do_not(self):
        for move_type in ('out_invoice', 'out_refund'):
            html = self._invoice_html(self._create_move(move_type))
            self.assertIn('hg-doc', html)
            self.assertIn('<div class="hg-line-title">Título</div>', html)
            self.assertNotIn('hg-reduced-vat', html)
        html = self._invoice_html(self._create_move('in_invoice'))
        self.assertNotIn('hg-doc', html)
        self.assertNotIn('hg-line-title', html)

    def test_standard_order_report_uses_the_design_but_pro_forma_does_not(self):
        order = self._order(self._create_lead())
        order.note = '<p>Nota del pedido</p>'
        html = self.env.ref('sale.action_report_saleorder')._render_qweb_html(order.ids)[0].decode()
        self.assertIn('hg-doc', html)
        self.assertIn('hg-reduced-vat', html)
        self.assertIn('Nota del pedido', html)
        html = self.env.ref('sale.action_report_pro_forma_invoice')._render_qweb_html(order.ids)[0].decode()
        self.assertNotIn('hg-doc', html)

    def test_bank_account_can_be_chosen_per_quote_and_reaches_its_invoices(self):
        company = self.env.company
        company.partner_id.bank_ids.unlink()
        first, second = self.env['res.partner.bank'].create([
            {'acc_number': number, 'partner_id': company.partner_id.id} for number in ('CUENTA-1', 'CUENTA-2')])
        langs = [code for code, _name in self.env['res.lang'].get_installed()]
        for chosen, bank, other in ((False, first, second), (second, second, first)):
            order = self._order(self._create_lead())
            order.hg_bank_id = chosen
            order.action_confirm()
            context = {'active_model': 'sale.order', 'active_ids': order.ids, 'active_id': order.id}
            self.env['sale.advance.payment.inv'].with_context(**context).create({
                'advance_payment_method': 'percentage', 'amount': 50}).create_invoices()
            advance = order.invoice_ids
            invoices = advance | order._create_invoices(final=True)
            self.assertEqual(len(invoices), 2)
            self.assertEqual(invoices.partner_bank_id, bank)
            for lang in langs:
                order.partner_id.lang = lang
                for html in (self._quote_html(order), self._invoice_html(advance)):
                    self.assertIn(bank.acc_number, html)
                    self.assertNotIn(other.acc_number, html)
