from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class HgCatalogPrice(models.Model):
    _name = 'hg.catalog.price'
    _description = 'Precio de catálogo de un producto según sus opciones'
    _order = 'product_tmpl_id, id'
    _rec_name = 'product_tmpl_id'

    product_tmpl_id = fields.Many2one('product.template', string='Producto', required=True, index=True,
                                      ondelete='cascade')
    value_ids = fields.Many2many(
        'product.attribute.value', 'hg_catalog_price_value_rel', string='Opciones', required=True,
        help='Las que fijan el precio, como ancho y largo. Las que no influyen, como el color, no se ponen.')
    price = fields.Float('Precio sin IVA', digits='Product Price', required=True)

    _sql_constraints = [
        ('price_positive', 'check(price > 0)', 'El precio debe ser mayor que cero.'),
    ]

    @api.constrains('product_tmpl_id', 'value_ids')
    def _check_value_ids(self):
        for template in self.product_tmpl_id:
            product_values = template.attribute_line_ids.value_ids
            seen = set()
            for row in template.hg_catalog_price_ids:
                values = row.value_ids
                names = ', '.join(values.mapped('name'))
                if not values or values - product_values or len(values) != len(values.attribute_id):
                    raise ValidationError(_(
                        'Tarifa de «%(product)s»: pon una opción por atributo, de las que tiene el producto (%(options)s).',
                        product=template.name, options=names))
                if values in seen:
                    raise ValidationError(_('Tarifa de «%(product)s»: %(options)s está repetido.',
                                            product=template.name, options=names))
                seen.add(values)


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    hg_catalog_price_ids = fields.One2many('hg.catalog.price', 'product_tmpl_id', string='Tarifa de catálogo',
                                           copy=True)

    def _get_catalog_price(self, values):
        """Fila de la tarifa que corresponde a las opciones elegidas (product.attribute.value), o vacío"""
        self.ensure_one()
        return self.hg_catalog_price_ids.filtered(lambda row: row.value_ids <= values)[:1]
