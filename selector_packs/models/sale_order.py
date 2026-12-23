from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    hg_pack_id = fields.Many2one('hg.pack', string='Pack web', readonly=True, copy=True, ondelete='set null')
