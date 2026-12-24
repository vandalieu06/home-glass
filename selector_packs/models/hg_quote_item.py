from odoo import _, fields, models


class HgQuoteItem(models.AbstractModel):
    _name = 'hg.quote.item'
    _description = 'Datos de una línea de presupuesto: comunes a pasos y conceptos fijos'

    quote_title = fields.Char('Título en el presupuesto', translate=True,
                              help='Si se deja vacío, se usa el nombre del producto.')
    quote_reference = fields.Char('Referencia')
    quote_description = fields.Text('Descripción en el presupuesto', translate=True,
                                    help='Sale debajo del título, en el presupuesto y en la factura. '
                                         'Se respetan los saltos de línea.')
    amount = fields.Float('Importe sin IVA', digits='Product Price')
    discount = fields.Float('Descuento (%)', digits='Discount')
    tax_id = fields.Many2one('account.tax', string='IVA', ondelete='restrict',
                             domain="[('type_tax_use', '=', 'sale')]",
                             help='Si se deja vacío, se usa el del producto.')

    _sql_constraints = [
        ('amount_positive', 'check(coalesce(amount, 0) >= 0)', 'El importe no puede ser negativo.'),
        ('discount_range', 'check(coalesce(discount, 0) between 0 and 100)',
         'El descuento debe estar entre 0 y 100.'),
    ]

    def _get_quote_taxes(self, product):
        self.ensure_one()
        return self.tax_id or product.taxes_id.filtered(lambda t: t.company_id == self.env.company)

    def _get_choice_text(self, variant, values, fixed_price, with_product=True):
        """'Plato Nature. Color: Blanco, Largo: 160'"""
        options = ', '.join(f'{v.attribute_id.name}: {v._get_pack_name(fixed_price)}' for v in values)
        return '. '.join(filter(None, [with_product and variant.product_tmpl_id.name, options]))

    def _get_product_price(self, variant, values):
        """Precio de catálogo de lo elegido; sin tarifa, el de venta del producto"""
        row = values and variant.product_tmpl_id._get_catalog_price(values)
        return row.price if row else variant.lst_price

    def _prepare_quote_line(self, variant, quantity, fixed_price, values=None, included=None):
        """Línea de presupuesto de este concepto o paso.
        :param values: product.attribute.value elegidos por el cliente
        :param included: textos de lo elegido en los pasos incluidos en este concepto
        """
        self.ensure_one()
        name = title = self.quote_title or variant.product_tmpl_id.name
        detail = ''
        if values is not None:
            detail = self._get_choice_text(variant, values, fixed_price, with_product=bool(self.quote_title))
        elif included:
            detail = _('Incluye: %s', '; '.join(included))
        if self.quote_reference:
            name = f'{name} ({self.quote_reference})'
        return {
            'product': variant,
            'title': title,
            'detail': detail,
            'name': '\n'.join(filter(None, [name, detail, self.quote_description])),
            'quantity': quantity,
            'price_unit': self.amount if fixed_price else self._get_product_price(variant, values),
            'discount': self.discount if fixed_price else 0.0,
            'taxes': self._get_quote_taxes(variant),
        }
