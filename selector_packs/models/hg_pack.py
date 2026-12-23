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
    step_ids = fields.One2many('hg.pack.step', 'pack_id', string='Pasos', copy=True,
                               default=lambda self: self._default_step_ids())
    concept_ids = fields.One2many('hg.pack.concept', 'pack_id', string='Conceptos fijos', copy=True)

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
        return super().copy(default)
