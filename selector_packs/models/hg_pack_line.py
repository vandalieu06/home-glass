from odoo import fields, models


class HgPackLine(models.Model):
    _name = 'hg.pack.line'
    _description = 'Producto que se muestra en un paso del pack'
    _order = 'id'
    _rec_name = 'product_tmpl_id'

    pack_step_id = fields.Many2one('hg.pack.step', string='Paso', required=True, index=True, ondelete='cascade')
    pack_id = fields.Many2one(related='pack_step_id.pack_id', store=True, index=True, ondelete='cascade')
    product_tmpl_id = fields.Many2one('product.template', string='Producto', required=True, index=True,
                                      ondelete='restrict')

    _sql_constraints = [
        # La web guarda lo elegido por producto: repetido en dos pasos, compartirían opciones
        ('pack_product_uniq', 'unique(pack_id, product_tmpl_id)', 'Ese producto ya está en este pack.'),
    ]
