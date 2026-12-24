from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    hg_quote_legal = fields.Text('Aviso legal del presupuesto', translate=True,
                                 help='Sale al final del presupuesto en PDF, por ejemplo la protección de datos. '
                                      'Si se deja vacío, no aparece.')
