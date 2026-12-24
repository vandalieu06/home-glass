import re
from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged

from .common import SelectorCase, create_user

NAME, EMAIL, PHONE = 'Zutano Borrable', 'zutano.borrable@example.com', '699887766'
URL = '/eliminar-mis-datos'


@tagged('post_install', '-at_install')
class TestPrivacy(SelectorCase):

    def _quote(self, **contact):
        contact = dict({'name': NAME, 'email': EMAIL, 'phone': PHONE}, **contact)
        return self._order(self._create_lead(**contact))

    def _request(self, **values):
        return self.env['hg.data.request'].create(dict({'email': EMAIL}, **values))

    def _find_traces(self, *texts):
        """Tablas y columnas donde sigue apareciendo alguno de los textos"""
        self.env['base'].flush()
        self.env.cr.execute("""
            SELECT c.table_name, c.column_name FROM information_schema.columns c
            JOIN information_schema.tables t USING (table_schema, table_name)
            WHERE c.table_schema = 'public' AND t.table_type = 'BASE TABLE'
              AND c.data_type IN ('text', 'character varying', 'jsonb')""")
        found = []
        for table, column in self.env.cr.fetchall():
            self.env.cr.execute(
                f'SELECT 1 FROM "{table}" WHERE "{column}"::text ILIKE ANY(%s) LIMIT 1', ([f'%{t}%' for t in texts],))
            if self.env.cr.rowcount:
                found.append(f'{table}.{column}')
        return found

    def _post_form(self, url, **data):
        page = self.url_open(url).text
        data['csrf_token'] = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
        return self.url_open(url, data=data).text

    # Formulario

    def test_form_needs_privacy_box_and_real_page(self):
        count = self.env['crm.lead'].search_count([])
        now = self._form_token(0)
        loaded, signature = now.split('-')
        for case in (
            {'privacy': False}, {'email': 'no es un email'}, {'website': 'http://spam.example.com'},
            {'form_token': ''}, {'form_token': 'x-ñ'}, {'form_token': now},
            {'form_token': f'{int(loaded) - 60}-{signature}'},  # hora cambiada a mano
        ):
            self.assertIn('error', self._create_lead(**case), case)
        self.assertEqual(self.env['crm.lead'].search_count([]), count)
        self.assertTrue(self._quote().opportunity_id.hg_privacy_date)

    def test_hourly_limits(self):
        orders = [self._quote(email=email) for email in (EMAIL, EMAIL.upper(), EMAIL, EMAIL, EMAIL)]
        self.assertIn('error', self._create_lead(email=EMAIL))
        self._quote(email='otra.persona@example.com')
        orders[0].opportunity_id.hg_privacy_date -= timedelta(hours=2)
        self._quote()

    # Páginas

    def test_legal_pages_in_every_language(self):
        languages = {lang.url_code: lang for lang in self.env['res.lang'].search([])}
        titles = set()
        for url in ('/legal', '/privacy', '/cookies', URL):
            for code in languages:
                response = self.url_open(f'/{code}{url}')
                self.assertEqual(response.status_code, 200, f'{code} {url}')
                titles.add(re.search(r'<h1>(.*?)</h1>', response.text).group(1))
        if len(languages) == 3:
            self.assertEqual(len(titles), 12, titles)
        self.assertIn('hg_contact_privacy', self.url_open('/contactus').text)

    # Petición en la web

    def test_web_request_reveals_nothing_and_link_works_once(self):
        self._quote()
        Request = self.env['hg.data.request']
        existing = self._post_form(URL, email=EMAIL)
        unknown = self._post_form(URL, email='nadie@example.com')
        blocked = self._post_form(URL, email=self.env.ref('base.partner_admin').email)
        strip = lambda page: re.sub(r'csrf_token: "[^"]*"', '', page)
        self.assertEqual(strip(existing), strip(unknown))
        self.assertEqual(strip(existing), strip(blocked))
        request = Request.search([('source', '=', 'web')])
        self.assertEqual((request.email, request.state), (EMAIL, 'draft'))

        mail = self.env['mail.mail'].search([('email_to', '=', EMAIL)])
        path = re.search(r'href="(https?://[^/]+)([^"]+)"', mail.body_html).group(2)
        self.assertIn('<form method="post"', self.url_open(path).text)  # abrir el enlace no basta: hay que pulsar el botón
        self.assertEqual(request.state, 'draft')
        self._post_form(path)
        self.assertEqual(request.state, 'new')
        self.assertNotIn('<form method="post"', self.url_open(path).text)  # ya no se puede usar

    def test_web_link_expires_and_is_limited(self):
        self._quote()
        Request = self.env['hg.data.request']
        for _i in range(5):
            Request._start_from_web(EMAIL, 'https://example.com')
        requests = Request.search([('email', '=', EMAIL)])
        self.assertEqual(len(requests), 3)
        request = requests[0]
        request.token_hash = Request._hash_token('abc')
        self.assertEqual(Request._get_by_token('abc'), request)
        old = fields.Datetime.now() - timedelta(hours=25)
        self.env['base'].flush()
        self.env.cr.execute('UPDATE hg_data_request SET create_date = %s WHERE id = %s', (old, request.id))
        request.invalidate_cache()
        self.assertFalse(Request._get_by_token('abc'))
        Request._gc_unconfirmed()
        self.assertFalse(request.exists())

    # Borrado

    def test_person_with_only_quotes_leaves_no_trace(self):
        first = self._quote()
        second = self._quote(name='Zutano B.', phone='699000111')
        self.assertNotEqual(first.partner_id, second.partner_id)
        first.message_post(body=f'Llamar a {NAME}', partner_ids=first.partner_id.ids, message_type='comment',
                           subtype_xmlid='mail.mt_comment', attachments=[('presupuesto.txt', b'x')])
        first.partner_id.message_post(body='Nota', message_type='comment')
        self.env['mail.mail'].create({'subject': 'Contacto', 'body_html': f'<p>{NAME} {EMAIL} {PHONE}</p>'})
        self.env['calendar.event'].create({
            'name': f'Visita {NAME}', 'start': '2030-01-01 10:00:00', 'stop': '2030-01-01 11:00:00',
            'partner_ids': [(6, 0, first.partner_id.ids)]})
        neighbour = self._quote(name='Vecina', email=f'otro.{EMAIL}', phone='688111222')
        texts = (NAME, 'Zutano B.', PHONE, '699000111')
        self.assertTrue(self._find_traces(*texts))

        self.env['hg.data.request']._start_from_web(EMAIL, 'https://example.com')
        request = self._request()
        self.assertIn(NAME, request.summary)
        request.action_erase()
        self.assertFalse((first | second).exists())
        self.assertEqual(request.state, 'done')
        self.assertIn('contactos (2)', request.result)

        # Queda solo el aviso final, que Odoo borra al enviarlo
        last_mail = self.env['mail.mail'].search([('email_to', '=', EMAIL)])
        self.assertEqual(len(last_mail), 1)
        last_mail.unlink()
        self.assertEqual(self._find_traces(*texts), [])
        self.assertFalse(self.env['mail.message'].search([('email_from', '=', EMAIL)]))
        # Un email que contiene el suyo es de otra persona
        self.assertEqual(neighbour.partner_id.email, f'otro.{EMAIL}')
        self.assertTrue(neighbour.exists().message_ids)

    def test_invoice_is_kept_as_it_was(self):
        order, quote = self._quote(), self._quote()
        partner = order.partner_id
        self.assertEqual(quote.partner_id, partner)
        partner.write({'street': 'Calle Mayor 1', 'vat': 'ES12345678Z', 'comment': 'Nota privada'})
        partner.message_post(body='Nota', message_type='comment')
        order.action_confirm()
        signed = self.env['ir.attachment'].create({
            'name': 'firmado.pdf', 'raw': b'x', 'res_model': 'sale.order', 'res_id': order.id})
        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice', 'partner_id': partner.id, 'invoice_date': '2026-01-01',
            'invoice_line_ids': [(0, 0, {'name': 'Reforma', 'price_unit': 100})]})
        draft = self.env['account.move'].create({
            'move_type': 'out_invoice', 'partner_id': partner.id,
            'invoice_line_ids': [(0, 0, {'name': 'Pendiente', 'price_unit': 50,
                                         'sale_line_ids': [(6, 0, order.order_line[:1].ids)]})]})
        invoice.action_post()
        report = self.env.ref('account.account_invoices')
        before = report._render_qweb_html(invoice.ids)[0]

        create_user(self.env, 'hg_gestion', 'sales_team.group_sale_manager')
        manager = self.env['res.users'].search([('login', '=', 'hg_gestion')])
        request = self._request().with_user(manager)
        request.action_erase()

        self.assertFalse(quote.exists())
        for record in (order, invoice, draft, signed, partner):
            self.assertTrue(record.exists(), record)
        self.assertEqual((partner.name, partner.vat, partner.street, partner.active),
                         (NAME, 'ES12345678Z', 'Calle Mayor 1', False))
        self.assertFalse(partner.email or partner.phone or partner.comment or partner.message_ids)
        self.assertEqual(report._render_qweb_html(invoice.ids)[0], before)
        self.assertIn('Se conserva', request.result)
        self.assertNotIn(NAME, request.result)
        self.assertFalse(request.email or request.partner_id)

    def test_portal_user_is_erased_and_internal_is_blocked(self):
        portal = create_user(self.env, 'hg_portal_borrar', 'base.group_portal')
        partner = portal.partner_id
        action = partner.action_hg_erase_data()
        request = self.env['hg.data.request'].with_context(**action['context']).create({})
        self.assertEqual(request.partner_id, partner)
        request.action_erase()
        self.assertFalse(portal.exists() or partner.exists())

        internal = create_user(self.env, 'hg_interno', 'base.group_user')
        for blocked in (internal.partner_id, self.env.company.partner_id):
            with self.assertRaises(UserError):
                self._request(email=False, partner_id=blocked.id).action_erase()
        with self.assertRaises(AccessError):
            self._request().with_user(internal).action_erase()
