from odoo import fields, models


class ProductAttributeValue(models.Model):
    _inherit = 'product.attribute.value'

    hg_pack_label = fields.Char(
        'Nombre en packs', translate=True,
        help='Nombre que ve el cliente en los packs de precio cerrado, si es distinto del de catálogo.')

    def _get_pack_name(self, fixed_price):
        self.ensure_one()
        return fixed_price and self.hg_pack_label or self.name
