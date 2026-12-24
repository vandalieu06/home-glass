from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class HgPackStep(models.Model):
    _name = 'hg.pack.step'
    _inherit = ['hg.quote.item']
    _description = 'Paso de un pack web'
    _order = 'sequence, id'
    _rec_name = 'step_id'

    pack_id = fields.Many2one('hg.pack', string='Pack', required=True, index=True, ondelete='cascade')
    step_id = fields.Many2one('hg.step', string='Paso', required=True, ondelete='restrict')
    sequence = fields.Integer('Orden', default=100)
    line_ids = fields.One2many('hg.pack.line', 'pack_step_id', string='Productos', copy=True)
    # copy=False: hg.pack.copy() lo apunta al concepto del pack nuevo
    included_concept_id = fields.Many2one(
        'hg.pack.concept', string='Incluido en', copy=False, ondelete='set null',
        help='Lo elegido en este paso sale como texto dentro del concepto, sin línea ni importe propios. '
             'Solo se aplica si el pack tiene precio cerrado.')
    products_summary = fields.Char('Productos que se muestran', compute='_compute_products_summary')

    _sql_constraints = [
        ('pack_step_uniq', 'unique(pack_id, step_id)', 'Este pack ya tiene ese paso.'),
    ]

    @api.constrains('included_concept_id', 'pack_id')
    def _check_included_concept_id(self):
        for step in self:
            if step.included_concept_id and step.included_concept_id.pack_id != step.pack_id:
                raise ValidationError(_('El paso «%s» está incluido en un concepto de otro pack.', step.step_id.name))

    def _get_products(self):
        return self._get_lines().product_tmpl_id

    def _get_lines(self):
        """Productos que salen en la web, en el orden de los pasos"""
        return self.line_ids.filtered('product_tmpl_id.active')

    @api.depends('line_ids.product_tmpl_id.name')
    def _compute_products_summary(self):
        for step in self:
            names = step.line_ids.mapped('product_tmpl_id.name')
            if not names:
                step.products_summary = _('Vacío: no sale en la web')
            elif len(names) <= 4:
                step.products_summary = ', '.join(names)
            else:
                step.products_summary = _('%s y %s más') % (', '.join(names[:3]), len(names) - 3)
