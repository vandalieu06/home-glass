from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    hg_pack_id = fields.Many2one('hg.pack', string='Pack web', readonly=True, copy=True, ondelete='set null')
    hg_bank_id = fields.Many2one('res.partner.bank', string='Cuenta para el pago', ondelete='set null',
                                 domain="[('partner_id.ref_company_ids', '=', company_id)]",
                                 help='Sale en el presupuesto y pasa a sus facturas. '
                                      'Si se deja vacía, se usa la primera cuenta de la empresa.')

    def _get_quote_bank(self):
        self.ensure_one()
        return self.hg_bank_id or self.company_id.partner_id.bank_ids[:1]

    def _prepare_invoice(self):
        values = super()._prepare_invoice()
        if self.hg_bank_id:
            values['partner_bank_id'] = self.hg_bank_id.id
        return values


class SaleAdvancePaymentInv(models.TransientModel):
    _inherit = 'sale.advance.payment.inv'

    def _prepare_invoice_values(self, order, name, amount, so_line):
        """La factura de anticipo no pasa por sale.order._prepare_invoice"""
        values = super()._prepare_invoice_values(order, name, amount, so_line)
        if order.hg_bank_id:
            values['partner_bank_id'] = order.hg_bank_id.id
        return values
