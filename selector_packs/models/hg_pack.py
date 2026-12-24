from odoo import _, api, fields, models


class HgPack(models.Model):
    _name = 'hg.pack'
    _description = 'Pack de reforma de la web'
    _inherit = ['image.mixin']
    _order = 'sequence, id'

    name = fields.Char('Nombre', required=True, translate=True)
    description = fields.Text('Descripción en la web', translate=True)
    sequence = fields.Integer('Orden', default=100)
    active = fields.Boolean('Activo', default=True)
    # copy=False: un pack nuevo o duplicado no sale en la web hasta publicarlo
    is_published = fields.Boolean('Publicado en la web', copy=False)
    step_ids = fields.One2many('hg.pack.step', 'pack_id', string='Pasos', copy=True,
                               default=lambda self: self._default_step_ids())
    concept_ids = fields.One2many('hg.pack.concept', 'pack_id', string='Conceptos fijos', copy=True)
    fixed_price = fields.Boolean(
        'Precio cerrado',
        help='El pack cuesta siempre lo mismo: la suma de los importes de sus conceptos y pasos. '
             'Sin marcar, se suman los precios de los productos elegidos.')
    currency_id = fields.Many2one('res.currency', string='Moneda', compute='_compute_currency_id')
    amount_untaxed = fields.Monetary('Base', compute='_compute_amounts')
    amount_tax = fields.Monetary('IVA total', compute='_compute_amounts')
    amount_total = fields.Monetary('Total con IVA', compute='_compute_amounts')

    @api.model
    def _default_step_ids(self):
        """Un pack nuevo empieza con todos los pasos, vacíos"""
        return [
            (0, 0, {'step_id': step.id, 'sequence': (index + 1) * 10})
            for index, step in enumerate(self.env['hg.step'].search([]))
        ]

    def copy(self, default=None):
        default = dict(default or {})
        default.setdefault('name', _('%s (copia)') % self.name)
        pack = super().copy(default)
        new_concepts = dict(zip(self.concept_ids, pack.concept_ids))
        for old_step, step in zip(self.step_ids, pack.step_ids):
            step.included_concept_id = new_concepts.get(old_step.included_concept_id)
        return pack

    def action_view_website(self):
        """Abre el pack en la web. Sin publicar, solo lo ven los usuarios internos"""
        self.ensure_one()
        return {'type': 'ir.actions.act_url', 'url': f'/reformas/packs/{self.id}', 'target': 'new'}

    def _compute_currency_id(self):
        self.currency_id = self.env.company.currency_id

    @api.depends(
        'fixed_price',
        'step_ids.amount', 'step_ids.discount', 'step_ids.tax_id', 'step_ids.line_ids.product_tmpl_id',
        'step_ids.included_concept_id',
        'concept_ids.amount', 'concept_ids.discount', 'concept_ids.tax_id', 'concept_ids.quantity',
        'concept_ids.product_tmpl_id',
    )
    def _compute_amounts(self):
        for pack in self:
            lines = []
            if pack.fixed_price:
                items = [(c, c.product_tmpl_id, c.quantity) for c in pack.concept_ids]
                items += [(s, s._get_products()[:1], 1) for s in pack._get_visible_steps()
                          if not s.included_concept_id]
                lines = [{
                    'quantity': quantity,
                    'price_unit': item.amount,
                    'discount': item.discount,
                    'taxes': item._get_quote_taxes(product),
                } for item, product, quantity in items]
            totals = pack._get_quote_totals(lines)
            pack.amount_untaxed = totals['amount_untaxed']
            pack.amount_tax = totals['amount_tax']
            pack.amount_total = totals['amount_total']

    def _get_visible_steps(self):
        """Pasos que salen en la web: los que tienen algún producto activo"""
        return self.step_ids.filtered(lambda step: step._get_products())

    def _get_quote_lines(self, choices):
        """Líneas del presupuesto: conceptos fijos y, después, lo elegido en cada paso.
        :param choices: lista de (hg.pack.step, product.product, product.attribute.value)
        """
        self.ensure_one()
        included = {}
        own_line = []
        for step, variant, values in choices:
            if self.fixed_price and step.included_concept_id:
                included.setdefault(step.included_concept_id, []).append(
                    step._get_choice_text(variant, values, self.fixed_price))
            else:
                own_line.append((step, variant, values))

        lines = []
        for concept in self.concept_ids:
            # También si el servicio está archivado: sin su línea, el pack cambiaría de precio
            variant = concept.product_tmpl_id.with_context(active_test=False).product_variant_ids[:1]
            lines.append(concept._prepare_quote_line(variant, concept.quantity, self.fixed_price,
                                                     included=included.get(concept)))
        for step, variant, values in own_line:
            lines.append(step._prepare_quote_line(variant, 1, self.fixed_price, values))
        return lines

    def _get_web_price(self):
        """Total con IVA de la tarjeta de la web. Sin precio cerrado, el de la elección más barata"""
        self.ensure_one()
        if self.fixed_price:
            return self.amount_total
        choices = []
        for step in self._get_visible_steps():
            variants = [variant for variant in map(lambda l: l._get_cheapest_variant(), step._get_lines()) if variant]
            if not variants:
                return 0.0
            choices.append((step, min(variants, key=lambda v: v.lst_price), self.env['product.attribute.value']))
        return self._get_quote_totals(self._get_quote_lines(choices))['amount_total']

    def _get_quote_totals(self, lines):
        """Base, IVA y total, con el mismo cálculo que el pedido de venta"""
        currency = self.env.company.currency_id
        untaxed = tax = 0.0
        for line in lines:
            result = line['taxes'].compute_all(
                line['price_unit'] * (1 - line['discount'] / 100.0), currency, line['quantity'])
            untaxed += currency.round(result['total_excluded'])
            tax += sum(t['amount'] for t in result['taxes'])
        untaxed, tax = currency.round(untaxed), currency.round(tax)
        return {'amount_untaxed': untaxed, 'amount_tax': tax, 'amount_total': currency.round(untaxed + tax)}
