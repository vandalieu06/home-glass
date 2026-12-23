import json

from odoo.tests import HttpCase, tagged

from .common import create_pack, create_user

API = '/homeglass/selector/api'


@tagged('post_install', '-at_install')
class TestSelectorHttp(HttpCase):

    def setUp(self):
        super().setUp()
        self.pack = create_pack(self.env)

    def _api(self, action, headers=None, **params):
        response = self.url_open(
            API, data=json.dumps({'jsonrpc': '2.0', 'params': dict(params, action=action)}),
            headers=dict({'Content-Type': 'application/json'}, **(headers or {})))
        return response.json()['result']

    def _create_lead(self, **contact):
        contact = dict({'name': 'Cliente Prueba', 'email': 'hg-test@example.com', 'phone': '612345678'}, **contact)
        plato = self.pack.step_ids[0]
        return self._api(
            'create_lead', pack_id=self.pack.id, selections={}, contact=contact,
            selected_product={str(plato.step_id.id): plato.line_ids.product_tmpl_id.id})

    def test_steps_follow_pack_order_and_skip_empty_ones(self):
        plato, azulejo = self.pack.step_ids[:2]
        steps = self._api('get_pack_categories', pack_id=self.pack.id)
        self.assertEqual([s['key'] for s in steps], [str(plato.step_id.id), str(azulejo.step_id.id)])
        plato.sequence = 1000
        steps = self._api('get_pack_categories', pack_id=self.pack.id)
        self.assertEqual([s['key'] for s in steps], [str(azulejo.step_id.id), str(plato.step_id.id)])

    def test_same_products_and_options_in_every_language(self):
        packs = self.env['hg.pack'].search([])
        langs = [code for code, _name in self.env['res.lang'].get_installed()]

        def options(pack, lang):
            # El navegador va en otro idioma: debe mandar el de la página
            headers = {'Accept-Language': 'fr-FR'}
            result = []
            for step in self._api('get_pack_categories', headers, pack_id=pack.id, lang=lang):
                for product in self._api('get_category_products', headers, pack_id=pack.id,
                                         category_key=step['key'], lang=lang):
                    values = [(a['id'], [v['id'] for v in a['values']]) for a in product['attributes']]
                    result.append((step['key'], product['base_product_id'], values, product['preselected_values']))
            return result

        for pack in packs:
            reference = options(pack, langs[0])
            self.assertTrue(reference, pack.name)
            for lang in langs[1:]:
                self.assertEqual(options(pack, lang), reference, f'{pack.name} en {lang}')

    def test_quote_contains_concepts_and_selected_products(self):
        order = self.env['sale.order'].browse(self._create_lead()['sale_order_id'])
        self.assertEqual(
            order.order_line.product_id.product_tmpl_id,
            self.pack.concept_ids.product_tmpl_id | self.pack.step_ids[0].line_ids.product_tmpl_id)

    def test_unknown_or_archived_pack_is_rejected(self):
        self.assertIn('error', self._api('create_lead', pack_id=0, contact={'name': 'x', 'email': 'x@example.com'}))
        self.pack.active = False
        self.assertIn('error', self._create_lead())

    def test_pdf_needs_token_or_internal_access(self):
        first, second = self._create_lead(), self._create_lead(name='Otro')
        url = '/print/presupuesto/%s' % first['sale_order_id']
        other_token = second['pdf_url'].split('access_token=')[1]
        for query in ('', '?access_token=', '?access_token=x', '?access_token=%C3%B1', f'?access_token={other_token}'):
            self.assertEqual(self.url_open(url + query).status_code, 404, query)
        self.assertEqual(self.url_open(first['pdf_url']).status_code, 200)

        create_user(self.env, 'hg_portal', 'base.group_portal')
        self.authenticate('hg_portal', 'hg_portal')
        self.assertEqual(self.url_open(url).status_code, 404)
        create_user(self.env, 'hg_responsable', 'sales_team.group_sale_manager')
        self.authenticate('hg_responsable', 'hg_responsable')
        self.assertEqual(self.url_open(url).status_code, 200)

    def test_public_form_never_changes_existing_contacts(self):
        # Con otro país, Odoo no reconoce que los dos teléfonos son el mismo y copiaría el del formulario
        self.env.company.country_id = self.env.ref('base.us')
        partner = self.env['res.partner'].create({
            'name': 'Cliente Real', 'email': 'hg-test@example.com', 'phone': '611 222 333'})
        same = self._create_lead(name=' cliente  REAL', phone='+34611222333')
        other = self._create_lead(name='Impostor', phone='699999999')
        orders = self.env['sale.order']
        self.assertEqual(orders.browse(same['sale_order_id']).partner_id, partner)
        self.assertNotEqual(orders.browse(other['sale_order_id']).partner_id, partner)
        self.assertEqual((partner.name, partner.phone), ('Cliente Real', '611 222 333'))
