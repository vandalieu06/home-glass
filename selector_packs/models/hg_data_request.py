import hashlib
import re
import secrets
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import email_normalize, html_escape

LINK_HOURS = 24
MAX_LINKS = 3  # por email en LINK_HOURS: que nadie llene el buzón de otra persona


class HgDataRequest(models.Model):
    _name = 'hg.data.request'
    _description = 'Solicitud de eliminación de datos personales'
    _order = 'id desc'

    email = fields.Char('Email', help='Se borra al cerrar la solicitud.')
    partner_id = fields.Many2one('res.partner', string='Contacto', ondelete='set null',
                                 help='Solo hace falta si el contacto no tiene email.')
    company_id = fields.Many2one('res.company', string='Compañía', required=True, default=lambda self: self.env.company)
    lang = fields.Char('Idioma', default=lambda self: self.env.lang)
    source = fields.Selection([('web', 'La pidió en la web'), ('manual', 'Creada por Home Glass')],
                              string='Origen', default='manual', required=True, readonly=True)
    state = fields.Selection([
        ('draft', 'Sin confirmar'), ('new', 'Pendiente'), ('done', 'Datos eliminados'), ('rejected', 'No procede'),
    ], string='Estado', default='new', required=True, readonly=True)
    token_hash = fields.Char(copy=False, groups='base.group_system')
    date_deadline = fields.Date('Fecha límite', readonly=True, help='La ley da un mes para responder.',
                                default=lambda self: fields.Date.today() + relativedelta(months=1))
    date_closed = fields.Datetime('Fecha de cierre', readonly=True)
    closed_by = fields.Many2one('res.users', string='Cerrada por', readonly=True)
    result = fields.Text('Qué se hizo', readonly=True)
    summary = fields.Html('Datos encontrados', compute='_compute_summary', sanitize=False)

    def name_get(self):
        return [(request.id, _('Solicitud de datos %s', request.id or '')) for request in self]

    # ------------------------------------------------------------
    # PETICIÓN DESDE LA WEB
    # ------------------------------------------------------------

    @api.model
    def _start_from_web(self, email, url):
        """Envía un enlace de confirmación si hay datos con ese email. No informa de si los hay"""
        email = email_normalize(email)
        if not email:
            return
        request = self.new({'email': email})
        data = request._find_data()
        if not (data['partners'] or data['leads']) or data['blocked']:
            return
        since = fields.Datetime.now() - timedelta(hours=LINK_HOURS)
        if self.search_count([('email', '=', email), ('source', '=', 'web'), ('create_date', '>=', since)]) >= MAX_LINKS:
            return
        token = secrets.token_urlsafe(32)
        request = self.create({
            'email': email, 'source': 'web', 'state': 'draft', 'token_hash': self._hash_token(token)})
        request._send_mail('mail_template_data_confirm', hg_url=f'{url}/{token}')

    @api.model
    def _hash_token(self, token):
        return hashlib.sha256((token or '').encode()).hexdigest()

    @api.model
    def _get_by_token(self, token):
        """Solicitud sin confirmar de un enlace todavía válido, o vacía"""
        since = fields.Datetime.now() - timedelta(hours=LINK_HOURS)
        return self.search([('state', '=', 'draft'), ('token_hash', '=', self._hash_token(token)),
                            ('create_date', '>=', since)], limit=1)

    def _confirm_from_web(self):
        self.ensure_one()
        if self.search_count([('email', '=', self.email), ('state', '=', 'new')]):
            self.unlink()  # ya hay una pendiente de la misma persona
            return
        self.write({'state': 'new', 'token_hash': False,
                    'date_deadline': fields.Date.today() + relativedelta(months=1)})
        if self.company_id.hg_privacy_email or self.company_id.email:
            self._send_mail('mail_template_data_notice')

    def _send_mail(self, template, **context):
        """A la cola: enviarlo aquí tardaría más y revelaría que el email existe"""
        self.env.ref(f'selector_packs.{template}').sudo().with_context(**context).send_mail(self.id)
        self.env.ref('mail.ir_cron_mail_scheduler_action').sudo()._trigger()

    @api.autovacuum
    def _gc_unconfirmed(self):
        since = fields.Datetime.now() - timedelta(hours=LINK_HOURS)
        self.search([('state', '=', 'draft'), ('create_date', '<', since)]).unlink()

    # ------------------------------------------------------------
    # BÚSQUEDA DE DATOS
    # ------------------------------------------------------------

    def _find_data(self):
        """Todo lo que hay en Odoo de esa persona, separado en lo que se borra y lo que hay que conservar"""
        self.ensure_one()
        env = self.sudo().with_context(active_test=False, lang='es_ES').env
        email = email_normalize(self.email or self.partner_id.email or '')
        Partner = env['res.partner']
        partners = Partner.browse(self.partner_id._origin.ids or self.partner_id.ids)
        if email:
            partners |= Partner.search([('email_normalized', '=', email)])
        # Direcciones de envío o factura de la misma persona. Los empleados de una empresa son otras personas
        children = partners
        while children:
            children = children.child_ids.filtered(lambda c: c.type != 'contact') - partners
            partners |= children
        ids = partners.ids

        users = env['res.users'].search([('partner_id', 'in', ids)])
        companies = env['res.company'].search([('partner_id', 'in', ids)])
        blocked = bool(companies or users.filtered(lambda u: not u.has_group('base.group_portal')))

        lead_domain = [('partner_id', 'in', ids)]
        if email:
            lead_domain = ['|', ('email_normalized', '=', email)] + lead_domain
        leads = env['crm.lead'].search(lead_domain)

        def with_partner(model, *names):
            domain = ['|'] * (len(names) - 1) + [(name, 'in', ids) for name in names]
            return env[model].search(domain)

        orders = with_partner('sale.order', 'partner_id', 'partner_invoice_id', 'partner_shipping_id')
        moves = with_partner('account.move', 'partner_id', 'commercial_partner_id', 'partner_shipping_id')
        pickings = with_partner('stock.picking', 'partner_id', 'owner_id') | orders.picking_ids
        transactions = with_partner('payment.transaction', 'partner_id')
        # La factura en borrador de un pedido confirmado está por emitir: también se queda
        confirmed = orders.filtered(lambda o: o.state in ('sale', 'done'))
        kept_moves = moves.filtered(lambda m: m.state == 'posted' or m.posted_before) | confirmed.invoice_ids
        kept_pickings = pickings.filtered(lambda p: p.state != 'cancel')
        kept_transactions = transactions.filtered(lambda t: t.state in ('pending', 'authorized', 'done'))
        kept_orders = orders.filtered(
            lambda o: o in confirmed or o.invoice_ids & kept_moves or o.picking_ids & kept_pickings
            or o.transaction_ids & kept_transactions)

        # Contactos que figuran en algo que se conserva
        kept_partners = (
            kept_orders.partner_id | kept_orders.partner_invoice_id | kept_orders.partner_shipping_id
            | kept_moves.partner_id | kept_moves.commercial_partner_id | kept_moves.partner_shipping_id
            | kept_pickings.partner_id | kept_pickings.owner_id | kept_transactions.partner_id
            | with_partner('account.payment', 'partner_id').partner_id
            | with_partner('account.bank.statement.line', 'partner_id').partner_id
            | with_partner('product.supplierinfo', 'name').name)
        parents = kept_partners
        while parents:
            parents = parents.parent_id - kept_partners
            kept_partners |= parents

        return {
            'email': email,
            'blocked': blocked,
            'users': users,
            'partners': partners,
            'kept_partners': partners & kept_partners,
            'leads': leads,
            'orders': orders - kept_orders,
            'kept_orders': kept_orders,
            'moves': moves - kept_moves,
            'kept_moves': kept_moves,
            'pickings': pickings - kept_pickings,
            'kept_pickings': kept_pickings,
            'transactions': transactions - kept_transactions,
            'events': env['calendar.event'].search(
                ['|', ('partner_ids', 'in', ids), ('opportunity_id', 'in', leads.ids)]),
        }

    @api.depends('email', 'partner_id', 'state')
    def _compute_summary(self):
        for request in self:
            request.summary = False
            if request.state != 'new' or not (request.email or request.partner_id):
                continue
            data = request._find_data()
            if data['blocked']:
                request.summary = '<p class="text-danger">%s</p>' % html_escape(request._get_blocked_message())
                continue

            def rows(title, *items):
                lines = ''.join(
                    f'<li><b>{html_escape(label)} ({len(records)})</b>: '
                    f'{html_escape(", ".join(records[:8].mapped("display_name")))}{"…" if len(records) > 8 else ""}</li>'
                    for label, records in items if records)
                return lines and f'<p class="mb-1"><b>{html_escape(title)}</b></p><ul>{lines}</ul>'

            deleted = data['partners'] - data['kept_partners']
            request.summary = (rows(
                _('Se eliminará, con sus mensajes, correos y archivos'),
                (_('Contactos'), deleted), (_('Oportunidades'), data['leads']), (_('Presupuestos'), data['orders']),
                (_('Facturas en borrador'), data['moves']), (_('Citas'), data['events']),
            ) + rows(
                _('Se conservará por obligación legal'),
                (_('Pedidos'), data['kept_orders']), (_('Facturas'), data['kept_moves']),
                (_('Entregas'), data['kept_pickings']),
                (_('Contactos, archivados y solo con nombre, NIF y dirección'), data['kept_partners']),
            )) or '<p>%s</p>' % html_escape(_('No hay ningún dato de esa persona.'))

    def _get_blocked_message(self):
        return _('Es la propia empresa o alguien con usuario de Odoo: sus datos no se pueden eliminar desde aquí.')

    # ------------------------------------------------------------
    # CIERRE
    # ------------------------------------------------------------

    def _check_can_close(self):
        self.ensure_one()
        if not self.env.user.has_group('sales_team.group_sale_manager'):
            raise AccessError(_('Solo un responsable de ventas puede cerrar solicitudes de datos.'))
        if self.state != 'new':
            raise UserError(_('Esta solicitud ya está cerrada.'))

    def action_erase(self):
        self._check_can_close()
        data = self._find_data()
        if data['blocked']:
            raise UserError(self._get_blocked_message())
        partner_ids = data['partners'].ids
        result, has_kept = self._erase(data)
        if partner_ids:
            # Sin datos personales. Sirve para repetir el borrado si se restaura una copia de seguridad
            result += '\n' + _('Nº interno de los contactos: %s', ', '.join(map(str, partner_ids)))
        self._close('done', result, has_kept)

    def action_reject(self):
        self._check_can_close()
        self._close('rejected', _('Cerrada sin eliminar datos.'))

    def _close(self, state, result, has_kept=False):
        request = self.sudo()
        if state == 'done' and request.email:
            request._send_mail('mail_template_data_done', hg_kept=has_kept)
        # Otras peticiones suyas sin confirmar
        if request.email:
            request.search([('email', '=', request.email), ('state', '=', 'draft')]).unlink()
        request.write({
            'state': state, 'result': result, 'email': False, 'partner_id': False, 'token_hash': False,
            'date_closed': fields.Datetime.now(), 'closed_by': self.env.user.id,
        })

    def _erase(self, data):
        """Borra lo encontrado. Devuelve un resumen sin datos personales y si queda algo por obligación legal"""
        partners, kept_partners = data['partners'], data['kept_partners']
        deleted_partners = partners - kept_partners
        deleted = self._format_counts(
            (_('contactos'), deleted_partners), (_('oportunidades'), data['leads']), (_('presupuestos'), data['orders']),
            (_('facturas en borrador'), data['moves']), (_('citas'), data['events']))
        kept = self._format_counts(
            (_('pedidos'), data['kept_orders']), (_('facturas'), data['kept_moves']),
            (_('entregas'), data['kept_pickings']), (_('contactos archivados'), kept_partners))

        # Con active_test=False, Odoo no deja archivar un contacto aunque su usuario ya esté archivado
        env = partners.with_context(active_test=True).env
        phones = [phone for phone in partners.mapped('phone_sanitized') if phone]
        self._erase_messages(data)
        env['snailmail.letter'].search([('partner_id', 'in', partners.ids)]).unlink()
        env['sms.sms'].search([('partner_id', 'in', partners.ids)]).unlink()
        env['website.visitor'].search(
            ['|', ('partner_id', 'in', partners.ids), ('lead_ids', 'in', data['leads'].ids)]).unlink()
        env['payment.token'].search([('partner_id', 'in', deleted_partners.ids), ('active', 'in', (True, False))]).unlink()
        env['calendar.filters'].search([('partner_id', 'in', partners.ids), ('active', 'in', (True, False))]).unlink()
        env['phone.blacklist'].search([('number', 'in', phones), ('active', 'in', (True, False))]).unlink()
        if data['email']:
            env['mail.blacklist'].search([('email', '=', data['email']), ('active', 'in', (True, False))]).unlink()
        data['events'].unlink()
        data['transactions'].unlink()
        data['pickings'].unlink()
        data['moves'].with_context(force_delete=True).unlink()
        data['orders'].filtered(lambda o: o.state != 'cancel').write({'state': 'cancel'})
        data['orders'].unlink()
        data['leads'].unlink()

        deleted_users = data['users'].filtered(lambda u: u.partner_id in deleted_partners)
        for user in data['users'] - deleted_users:
            user.write({'login': f'eliminado-{user.id}', 'active': False})
        deleted_users.unlink()
        # Primero las direcciones y luego la persona de la que dependen
        deleted_partners.with_env(env).sorted(lambda p: bool(p.parent_id), reverse=True).unlink()
        kept_partners.with_env(env).write({
            'email': False, 'phone': False, 'mobile': False, 'website': False, 'function': False, 'title': False,
            'comment': False, 'image_1920': False, 'category_id': [(5, 0, 0)], 'active': False,
        })

        text = _('Eliminado: %s.', deleted) if deleted else _('No había nada que eliminar.')
        if kept:
            text += '\n' + _('Se conserva por ley: %s.', kept)
        return text, bool(kept)

    @api.model
    def _format_counts(self, *items):
        return ', '.join(f'{label} ({len(records)})' for label, records in items if records)

    def _erase_messages(self, data):
        """Mensajes y correos de esa persona, también los que solo la citan por su email"""
        env, email, partner_ids = data['partners'].env, data['email'], data['partners'].ids
        Message, Mail = env['mail.message'], env['mail.mail']
        messages = Message.search([('author_id', 'in', partner_ids)])
        mails = Mail.search([('recipient_ids', 'in', partner_ids)])
        for key in ('partners', 'kept_orders', 'kept_pickings', 'kept_moves'):
            domain = [('model', '=', data[key]._name), ('res_id', 'in', data[key].ids)]
            if key != 'partners':
                # En lo que se conserva queda el historial de cambios, que no lleva datos de contacto
                domain.append(('message_type', 'in', ('email', 'comment', 'sms', 'snailmail')))
            messages |= Message.search(domain)
        if email:
            exact = re.compile(r'(?<![\w.+-])%s(?![\w-]|\.\w)' % re.escape(email), re.I)
            pattern = re.sub(r'([\\%_])', r'\\\1', email)
            messages |= Message.search(
                ['|', '|', ('email_from', 'ilike', pattern), ('reply_to', 'ilike', pattern), ('body', 'ilike', pattern)],
            ).filtered(lambda m: exact.search(' '.join(filter(None, [m.email_from, m.reply_to, m.body]))))
            # Los del formulario de contacto llevan los datos en body_html
            mails |= Mail.search(
                ['|', '|', ('email_to', 'ilike', pattern), ('email_cc', 'ilike', pattern), ('body_html', 'ilike', pattern)],
            ).filtered(lambda m: exact.search(' '.join(filter(None, [m.email_to, m.email_cc, m.body_html]))))
        mails |= Mail.search([('mail_message_id', 'in', messages.ids)])
        messages |= mails.mail_message_id
        # Los archivos de lo que se conserva (factura, presupuesto firmado) son parte del documento
        kept = {(r._name, r.id) for key in ('kept_orders', 'kept_pickings', 'kept_moves') for r in data[key]}
        attachments = messages.attachment_ids.filtered(lambda a: (a.res_model, a.res_id) not in kept)
        attachments |= env['ir.attachment'].search([
            ('res_model', '=', 'res.partner'), ('res_id', 'in', partner_ids), ('res_field', '=', False)])
        attachments.unlink()
        mails.unlink()
        messages.exists().unlink()


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def action_hg_erase_data(self):
        """Abre la solicitud pendiente de esta persona, o una nueva con sus datos"""
        self.ensure_one()
        request = self.env['hg.data.request'].search([
            ('state', '=', 'new'), '|', ('partner_id', '=', self.id),
            ('email', '=', self.email_normalized or '-')], limit=1)
        return {
            'type': 'ir.actions.act_window',
            'name': _('Eliminar datos personales'),
            'res_model': 'hg.data.request',
            'view_mode': 'form',
            'res_id': request.id,
            'context': {'default_partner_id': self.id, 'default_email': self.email_normalized or False,
                        'default_lang': self.lang},
        }
