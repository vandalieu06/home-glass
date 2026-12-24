from odoo import _, fields, http
from odoo.http import request
from odoo.exceptions import AccessError, UserError
from odoo.tools import consteq, email_normalize, formatLang, hmac, html_escape, plaintext2html
from datetime import timedelta
import json
import time


# Protección del formulario, que es público
MIN_FORM_SECONDS = 3
MAX_QUOTES_PER_EMAIL = 5  # por hora
MAX_QUOTES = 60  # por hora, entre todos


class SelectorPacksController(http.Controller):

    # ============================================
    # RUTAS HTTP PRINCIPALES
    # ============================================

    @http.route('/reformas/packs', type='http', auth='public', website=True)
    def list_packs(self, **kwargs):
        packs = self._get_web_packs()

        values = {
            'packs': packs,
        }
        return request.render('selector_packs.packs_home', values)

    @http.route('/reformas/packs/<int:pack_id>', type='http', auth='public', website=True)
    def pack_selector(self, pack_id, **kwargs):
        pack = self._get_pack(pack_id)
        if not pack:
            return request.redirect('/reformas/packs')

        products = self._get_pack_products(pack_id)
        categories_data = self._get_pack_categories(pack_id)

        labour_products = [
            {'name': line['title'], 'price': line['price_unit'] * line['quantity']}
            for line in pack._get_quote_lines([])
        ]

        values = {
            'pack': pack,
            'products': products,
            'labour_products': labour_products,
            'categories_data': categories_data,
            'total_steps': len(categories_data),
            'form_token': self._get_form_token(),
        }
        return request.render('selector_packs.pack_selector', values)

    # ============================================
    # IMÁGENES PÚBLICAS DEL SELECTOR
    # ============================================

    PUBLIC_IMAGE_FIELDS = ('image_128', 'image_256', 'image_512', 'image_1024', 'image_1920')

    @http.route('/homeglass/pack/<int:pack_id>/image/<string:field>', type='http', auth='public')
    def pack_image(self, pack_id, field, **kwargs):
        """Imagen de un pack publicado, visible sin login"""
        return self._public_image(self._get_pack(pack_id), field, kwargs.get('unique'))

    @http.route('/homeglass/image/<int:product_tmpl_id>/<string:field>', type='http', auth='public')
    def selector_image(self, product_tmpl_id, field, **kwargs):
        """Imagen de un producto de algún pack, visible sin login.
        Sin website_sale el usuario público no puede leer product.template y /web/image
        devuelve el placeholder; aquí se sirve con sudo, solo para productos del selector."""
        lines = request.env['hg.pack.line'].sudo().search([('product_tmpl_id', '=', product_tmpl_id)], limit=1)
        return self._public_image(lines.product_tmpl_id, field, kwargs.get('unique'))

    def _public_image(self, record, field, unique=None):
        if not record or field not in self.PUBLIC_IMAGE_FIELDS:
            return request.not_found()
        return request.env['ir.http'].sudo()._content_image(
            model=record._name, res_id=record.id, field=field, unique=unique,
        )

    # ============================================
    # API JSON CENTRALIZADA
    # ============================================

    @http.route('/homeglass/selector/api', type='json', auth='public', methods=['POST'], csrf=False)
    def selector_api(self, **kw):
        json_body = request.jsonrequest
        params = json_body.get('params', {}) if isinstance(json_body, dict) else json_body
        action = params.get('action')

        # Idioma de la página: esta ruta no pasa por website y usaría el del navegador
        lang = params.get('lang')
        if lang and lang in dict(request.env['res.lang'].get_installed()):
            request.context = dict(request.context, lang=lang)

        if not action:
            return {'error': 'Missing action'}

        result = None
        if action == 'get_packs':
            result = self._get_packs(params)
        elif action == 'get_pack_products':
            result = self._get_pack_products_api(params)
        elif action == 'get_pack_categories':
            result = self._get_pack_categories(params.get('pack_id'))
        elif action == 'get_category_products':
            result = self._get_category_products_with_attributes(
                params.get('pack_id'), params.get('category_key')
            )
        elif action == 'validate_selections':
            result = self._validate_selections(params)
        elif action == 'create_lead':
            result = self._create_lead(params)
        else:
            return {'error': f'Invalid action: {action}'}

        if isinstance(result, dict) and result.get('error'):
            return {'error': result.get('error')}

        return result

    # ============================================
    # ACCIONES API
    # ============================================

    def _get_packs(self, payload):
        packs = self._get_web_packs()

        return {
            'packs': [
                {
                    'id': p.id,
                    'name': p.name,
                    'description': p.description or '',
                    'image': f'/homeglass/pack/{p.id}/image/image_1024',
                }
                for p in packs
            ]
        }

    def _get_pack_products_api(self, payload):
        pack_id = payload.get('pack_id')
        if not pack_id:
            return {'error': 'Missing pack_id'}

        products = self._get_pack_products(pack_id)

        return {
            'products': products,
            'total_steps': len(products),
        }

    def _get_line_options(self, line):
        """Opciones de un producto dentro de un pack: lo que se ofrece y lo marcado de entrada"""
        product = line.product_tmpl_id
        attributes = []
        for attribute_line in product.attribute_line_ids:
            attribute = attribute_line.attribute_id
            attributes.append(dict({
                'id': attribute.id,
                'name': attribute.name,
                'values': [
                    {'id': v.id, 'name': v._get_pack_name(line.pack_id.fixed_price)}
                    for v in line._get_offered_values(attribute_line)
                ],
            }, **self._get_attribute_cascade(attribute)))
        attributes.sort(key=lambda a: a.get('order', 999))
        return {
            'attributes': attributes,
            'is_preselected': bool(line.default_value_ids),
            'preselected_values': {v.attribute_id.id: v.id for v in line.default_value_ids},
            'info_text': line.info_text or '',
            # Con tarifa, solo existen estas combinaciones. El precio solo se envía si influye en el pack
            'catalog': [
                dict({'values': row.value_ids.ids}, **({} if line.pack_id.fixed_price else {'price': row.price}))
                for row in line._get_catalog_prices()
            ],
        }

    def _get_category_products_with_attributes(self, pack_id, category_key):
        step = self._get_pack(pack_id).step_ids.filtered(lambda s: str(s.step_id.id) == str(category_key))
        return [dict(self._get_line_data(line), **self._get_line_options(line)) for line in step._get_lines()]

    def _validate_selections(self, payload):
        """Comprueba lo elegido y devuelve los totales, sin crear nada"""
        pack = self._get_pack(payload.get('pack_id'))
        try:
            choices = self._get_choices(pack, payload)
        except UserError as error:
            return {'error': str(error)}
        return dict(pack._get_quote_totals(pack._get_quote_lines(choices)), valid=True)

    def _create_lead(self, payload):
        contact = payload.get('contact') or {}
        if not contact.get('name') or not contact.get('email'):
            return {'error': _('Nombre y email son requeridos')}
        error = self._check_form(contact, payload.get('form_token'))
        if error:
            return {'error': error}

        pack = self._get_pack(payload.get('pack_id'))
        try:
            choices = self._get_choices(pack, payload)
        except UserError as error:
            return {'error': str(error)}

        partner = self._create_or_get_partner(contact.get('email'), contact.get('name'), contact.get('phone'))

        lead = request.env['crm.lead'].sudo().create({
            'name': f'Presupuesto {pack.name} - {contact.get("name")}',
            'partner_id': partner.id,
            # Los de la ficha: Odoo copia al contacto el email y el teléfono del lead si difieren
            'email_from': partner.email,
            'phone': partner.phone,
            'team_id': self._get_sales_team(),
            'user_id': request.env.ref('base.user_admin').id,
            'hg_privacy_date': fields.Datetime.now(),
        })

        # Comercial de la oportunidad, sin otro aviso: por defecto quedaría «Public user»
        SaleOrder = request.env['sale.order'].sudo().with_context(mail_auto_subscribe_no_notify=True)
        sale_order = SaleOrder.create({
            'partner_id': partner.id,
            'user_id': lead.user_id.id,
            'opportunity_id': lead.id,
            'origin': lead.name,
            'hg_pack_id': pack.id,
        })
        quote_lines = pack._get_quote_lines(choices)
        sale_order.order_line = [
            (0, 0, {
                'sequence': (index + 1) * 10,
                'product_id': line['product'].id,
                'name': line['name'],
                'product_uom_qty': line['quantity'],
                'price_unit': line['price_unit'],
                'discount': line['discount'],
                'tax_id': [(6, 0, sale_order.fiscal_position_id.map_tax(line['taxes']).ids)],
            })
            for index, line in enumerate(quote_lines)
        ]
        lead.description = self._build_description(sale_order, quote_lines, (contact.get('message') or '').strip())

        return {
            'lead_id': lead.id,
            'sale_order_id': sale_order.id,
            'pdf_url': f'/print/presupuesto/{sale_order.id}?access_token={sale_order._portal_ensure_token()}',
            'status': 'created',
        }

    # ============================================
    # MÉTODOS AUXILIARES
    # ============================================

    def _get_form_token(self):
        """Hora de carga de la página, firmada para que el navegador no la pueda cambiar"""
        now = str(int(time.time()))
        return f"{now}-{hmac(request.env(su=True), 'hg_selector_form', now)}"

    def _check_form(self, contact, token):
        """Motivo por el que no se admite el envío, o None"""
        if not contact.get('privacy'):
            return _('Marca la casilla de la política de privacidad para continuar.')
        email = email_normalize(contact.get('email'))
        if not email:
            return _('El email no es válido.')

        loaded, _sep, signature = str(token or '').partition('-')
        expected = hmac(request.env(su=True), 'hg_selector_form', loaded)
        # «website» es un campo invisible: solo lo rellenan los robots
        if contact.get('website') or not consteq(expected.encode(), signature.encode()):
            return _('No se ha podido enviar. Recarga la página y vuelve a intentarlo.')
        if time.time() - int(loaded) < MIN_FORM_SECONDS:
            return _('Espera unos segundos y vuelve a intentarlo.')

        Lead = request.env['crm.lead'].sudo().with_context(active_test=False)
        recent = [('hg_privacy_date', '>=', fields.Datetime.now() - timedelta(hours=1))]
        if Lead.search_count(recent + [('email_normalized', '=', email)]) >= MAX_QUOTES_PER_EMAIL:
            return _('Has pedido varios presupuestos en la última hora. Inténtalo más tarde o llámanos.')
        total = Lead.search_count(recent)
        if total >= MAX_QUOTES:
            return _('Ahora mismo no podemos crear más presupuestos. Inténtalo más tarde o llámanos.')
        company = request.env.company.sudo()
        if total == MAX_QUOTES - 1 and (company.hg_privacy_email or company.email):
            request.env.ref('selector_packs.mail_template_form_limit').sudo().send_mail(company.id)

    def _get_web_packs(self):
        return request.env['hg.pack'].sudo().search([('is_published', '=', True)])

    def _get_pack(self, pack_id):
        """Pack visible en la web, o vacío. pack_id puede venir del navegador.
        Los usuarios internos ven también los que están sin publicar, para probarlos."""
        try:
            pack_id = int(pack_id)
        except (TypeError, ValueError):
            pack_id = 0
        domain = [('id', '=', pack_id)]
        if not request.env.user.has_group('base.group_user'):
            domain.append(('is_published', '=', True))
        return request.env['hg.pack'].sudo().search(domain)

    def _get_xml_name(self, record):
        """Nombre del XML ID sin prefijo de módulo ('selector_packs.plato_nature' -> 'plato_nature')"""
        return (record.get_external_id().get(record.id) or '').split('.')[-1]

    def _get_pack_products(self, pack_id):
        return [self._get_line_data(line) for line in self._get_pack(pack_id).step_ids._get_lines()]

    def _get_line_data(self, line):
        product = line.product_tmpl_id
        catalog_prices = line._get_catalog_prices().mapped('price')
        return {
            'id': line.id,
            'name': product.name,
            'base_product_id': product.id,
            'category': str(line.pack_step_id.step_id.id),
            # Con tarifa, el más bajo: el exacto depende de lo que elija. Lo incluido en un concepto no suma
            'price': 0.0 if line.pack_step_id.included_concept_id else min(catalog_prices, default=product.list_price),
            'image': f'/homeglass/image/{product.id}/image_1024' if product.image_1024 else False,
        }

    def _get_pack_categories(self, pack_id):
        """Pasos del pack en su orden, solo los que tienen productos"""
        grouped = {}
        for product in self._get_pack_products(pack_id):
            grouped.setdefault(product['category'], []).append(product)

        steps = request.env['hg.step'].sudo().with_context(active_test=False)
        return [
            {
                'key': key,
                'name': steps.browse(int(key)).name,
                'products': products,
                'single_product': len(products) == 1,
            }
            for key, products in grouped.items()
        ]

    def _get_attribute_cascade(self, attribute):
        """En los muebles se elige primero el modelo, luego el acabado y por último el tipo"""
        cascade = ['attr_modelo_mueble', 'attr_acabado_mueble', 'attr_tipo_mueble']
        name = self._get_xml_name(attribute)
        if name not in cascade:
            return {}
        position = cascade.index(name)
        previous = position and request.env.ref(f'selector_packs.{cascade[position - 1]}', raise_if_not_found=False)
        return {'order': position + 1, 'depends_on': previous.id if previous else None}

    def _create_or_get_partner(self, email, name, phone):
        """Reutiliza un contacto solo si coinciden email, nombre y teléfono; si no, crea otro.
        El formulario es público: conocer el email de un cliente no debe permitir modificar
        su ficha ni ver sus datos en el PDF."""
        Partner = request.env['res.partner'].sudo()
        email = (email or '').strip()
        name = (name or '').strip()
        phone = (phone or '').strip()

        def name_key(value):
            return ' '.join((value or '').split()).casefold()

        def phone_key(value):
            # Últimos 9 dígitos: '+34 612 345 678' y '612345678' son el mismo teléfono
            return ''.join(c for c in (value or '') if c.isdigit())[-9:]

        normalized = email_normalize(email)
        if normalized:
            for partner in Partner.search([('email_normalized', '=', normalized)]):
                if name_key(partner.name) == name_key(name) and phone_key(partner.phone) == phone_key(phone):
                    return partner

        return Partner.create({
            'name': name,
            'email': email,
            'phone': phone,
        })

    def _get_choices(self, pack, payload):
        """Lo elegido en cada paso, comprobado contra lo que ofrece el pack: lo envía el navegador.
        :return: lista de (hg.pack.step, product.product, product.attribute.value)
        """
        if not pack:
            raise UserError(_('El pack no existe.'))

        def get_dict(data, key):
            value = data.get(key)
            return value if isinstance(value, dict) else {}

        selected_product = get_dict(payload, 'selected_product')
        selections = get_dict(payload, 'selections')

        choices = []
        for step in pack._get_visible_steps():
            chosen = str(selected_product.get(str(step.step_id.id)) or '')
            pack_line = step._get_lines().filtered(lambda l: str(l.product_tmpl_id.id) == chosen)
            template = pack_line.product_tmpl_id
            if not template:
                raise UserError(_('Elige un producto en el paso «%s».', step.step_id.name))

            selection = get_dict(selections, chosen)
            combination = request.env['product.template.attribute.value'].sudo()
            for line in template.attribute_line_ids:
                offered = pack_line._get_offered_values(line)
                value_id = str(selection.get(str(line.attribute_id.id)) or '')
                value = line.product_template_value_ids.filtered(
                    lambda v: v.ptav_active and v.product_attribute_value_id in offered
                    and str(v.product_attribute_value_id.id) == value_id)
                if not value:
                    raise UserError(_('Elige una opción de «%(option)s» en «%(product)s».',
                                      option=line.attribute_id.name, product=template.name))
                combination |= value

            variant = template._get_variant_for_combination(combination)
            values = combination.product_attribute_value_id
            if not variant.active or template.hg_catalog_price_ids and not template._get_catalog_price(values):
                raise UserError(_('Esa combinación de «%s» no está disponible.', template.name))
            choices.append((step, variant, values))
        if not choices:
            raise UserError(_('Este pack todavía no tiene productos.'))
        return choices

    def _get_sales_team(self):
        team = request.env['crm.team'].sudo().search([], limit=1)
        return team.id if team else False

    # ============================================
    # RUTA PARA GENERAR PDF DEL PRESUPUESTO
    # ============================================

    @http.route('/print/presupuesto/<int:sale_order_id>', type='http', auth='public', methods=['GET'])
    def print_presupuesto(self, sale_order_id, access_token=None, **kwargs):
        order = request.env['sale.order'].sudo().browse(sale_order_id).exists()
        # 404 también sin permiso, para no revelar qué presupuestos existen
        if not order or not self._can_access_presupuesto(order, access_token):
            return request.not_found()

        report = request.env.ref('selector_packs.action_report_presupuesto').sudo()
        pdf_content, _ = report.sudo()._render_qweb_pdf(order.ids)

        pdfheaders = [
            ('Content-Type', 'application/pdf'),
            ('Content-Length', len(pdf_content)),
            ('Content-Disposition', f'attachment; filename="Presupuesto_{order.name}.pdf"'),
        ]
        return request.make_response(pdf_content, headers=pdfheaders)

    def _can_access_presupuesto(self, order, access_token):
        """Acceso con el token del pedido o como usuario interno con lectura sobre él"""
        if access_token and order.access_token and consteq(order.access_token.encode(), access_token.encode()):
            return True

        user = request.env.user
        if not user.has_group('base.group_user'):
            return False
        try:
            user_order = order.with_user(user)
            user_order.check_access_rights('read')
            user_order.check_access_rule('read')
        except AccessError:
            return False
        return True

    def _build_description(self, order, quote_lines, contact_msg=''):
        """Resumen del presupuesto para la oportunidad. Los importes son los del pedido"""
        def amount(value):
            return html_escape(formatLang(request.env, value, currency_obj=order.currency_id))

        rows = ''
        for line in quote_lines:
            rows += f"<li><b>{html_escape(line['title'])}</b>"
            if line['detail']:
                rows += f": {html_escape(line['detail'])}"
            if not order.hg_pack_id.fixed_price:
                rows += f" - {amount(line['price_unit'] * line['quantity'])}"
            rows += '</li>'

        description = (
            f"<b>PRESUPUESTO - {html_escape(order.hg_pack_id.name)}</b><br/><br/>"
            f"<b>SELECCIONES:</b><br/><ul>{rows}</ul>"
            f"Base: {amount(order.amount_untaxed)}<br/>IVA: {amount(order.amount_tax)}<br/>"
            f"<b>TOTAL CON IVA: {amount(order.amount_total)}</b>"
        )
        if contact_msg:
            description += f"<br/><br/><b>MENSAJE CLIENTE:</b><br/>{plaintext2html(contact_msg)}"
        return description
