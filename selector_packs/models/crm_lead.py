from odoo import fields, models


class CrmLead(models.Model):
    _inherit = 'crm.lead'

    hg_privacy_date = fields.Datetime('Política de privacidad leída', readonly=True, copy=False,
                                      help='Cuándo marcó la casilla al pedir el presupuesto en la web.')
