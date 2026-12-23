from odoo import _, api, fields, models


class HgPackStep(models.Model):
    _name = 'hg.pack.step'
    _description = 'Paso de un pack web'
    _order = 'sequence, id'
    _rec_name = 'step_id'

    pack_id = fields.Many2one('product.template', string='Pack', required=True, index=True, ondelete='cascade')
    step_id = fields.Many2one('hg.step', string='Paso', required=True, ondelete='restrict')
    sequence = fields.Integer('Orden', default=100)
    line_ids = fields.One2many('pack.products', 'hg_pack_step_id', string='Productos')
    products_summary = fields.Char('Productos que se muestran', compute='_compute_products_summary')

    _sql_constraints = [
        ('pack_step_uniq', 'unique(pack_id, step_id)', 'Este pack ya tiene ese paso.'),
    ]

    @api.depends('line_ids.base_product_id.name')
    def _compute_products_summary(self):
        for step in self:
            names = step.line_ids.mapped('base_product_id.name')
            if not names:
                step.products_summary = _('Vacío: no sale en la web')
            elif len(names) <= 4:
                step.products_summary = ', '.join(names)
            else:
                step.products_summary = _('%s y %s más') % (', '.join(names[:3]), len(names) - 3)
