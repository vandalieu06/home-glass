from odoo import fields, models


class HgPackConcept(models.Model):
    _name = 'hg.pack.concept'
    _inherit = ['hg.quote.item']
    _description = 'Concepto siempre incluido en un pack'
    _order = 'sequence, id'
    _rec_name = 'product_tmpl_id'

    pack_id = fields.Many2one('hg.pack', string='Pack', required=True, index=True, ondelete='cascade')
    sequence = fields.Integer('Orden', default=100)
    product_tmpl_id = fields.Many2one('product.template', string='Servicio', required=True, ondelete='restrict')
    service_price = fields.Float('Precio del servicio', related='product_tmpl_id.list_price',
                                 help='El de la ficha del servicio, sin IVA. Se usa si el pack no tiene precio cerrado.')
    quantity = fields.Integer('Cantidad', default=1, required=True)

    _sql_constraints = [
        ('quantity_positive', 'check(quantity > 0)', 'La cantidad debe ser mayor que cero.'),
    ]
