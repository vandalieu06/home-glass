from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    hg_quote_legal = fields.Text('Aviso legal del presupuesto',
                                 help='Sale al final del presupuesto en PDF, por ejemplo la protección de datos. '
                                      'Si se deja vacío, no aparece.')
    hg_privacy_email = fields.Char('Avisos de privacidad',
                                   help='Recibe un aviso cuando alguien pide que se eliminen sus datos o si la web '
                                        'recibe demasiados presupuestos. Vacío: el email de la empresa.')
