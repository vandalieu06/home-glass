import json
import time

from odoo.tests import HttpCase, new_test_user
from odoo.tools import hmac

API = '/homeglass/selector/api'


def create_pack(env, name='Pack de prueba'):
    """Pack con dos pasos con productos (el segundo, con dos), el resto vacíos y un concepto fijo"""
    pack = env['hg.pack'].create({'name': name, 'is_published': True})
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


class SelectorCase(HttpCase):

    def setUp(self):
        super().setUp()
        self.pack = create_pack(self.env)

    def _api(self, action, headers=None, **params):
        response = self.url_open(
            API, data=json.dumps({'jsonrpc': '2.0', 'params': dict(params, action=action)}),
            headers=dict({'Content-Type': 'application/json'}, **(headers or {})))
        return response.json()['result']

    def _choose(self, pack, index=0):
        """Primer (index=0) o último (index=-1) producto y valores que la web ofrece en cada paso"""
        selected, selections = {}, {}
        for step in self._api('get_pack_categories', pack_id=pack.id):
            product = self._api('get_category_products', pack_id=pack.id, category_key=step['key'])[index]
            selected[step['key']] = product['base_product_id']
            catalog = product['catalog'][index]['values'] if product['catalog'] else []
            selections[str(product['base_product_id'])] = {
                str(a['id']): next((v['id'] for v in a['values'] if v['id'] in catalog), a['values'][index]['id'])
                for a in product['attributes']}
        return {'selected_product': selected, 'selections': selections}

    def _form_token(self, seconds=60):
        """El de una página cargada hace esos segundos"""
        loaded = str(int(time.time()) - seconds)
        return f"{loaded}-{hmac(self.env, 'hg_selector_form', loaded)}"

    def _create_lead(self, pack=None, choice=None, form_token=None, **contact):
        pack = pack or self.pack
        contact = dict({'name': 'Cliente Prueba', 'email': 'hg-test@example.com', 'phone': '612345678', 'privacy': True}, **contact)
        return self._api('create_lead', pack_id=pack.id, contact=contact,
                         form_token=self._form_token() if form_token is None else form_token,
                         **(choice or self._choose(pack)))

    def _order(self, result):
        self.assertNotIn('error', result)
        return self.env['sale.order'].browse(result['sale_order_id'])
