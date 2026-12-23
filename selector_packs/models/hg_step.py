from odoo import fields, models


class HgStep(models.Model):
    _name = 'hg.step'
    _description = 'Paso del selector de packs'
    _order = 'sequence, id'

    name = fields.Char('Nombre', required=True, translate=True)
    sequence = fields.Integer('Orden', default=100)
    active = fields.Boolean('Activo', default=True,
                            help='Un paso archivado no se propone en los packs nuevos.')

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Ya existe un paso con ese nombre.'),
    ]
