from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    # copy=False: copy() duplica los pasos y coloca en ellos las líneas copiadas
    hg_pack_step_ids = fields.One2many(
        'hg.pack.step', 'pack_id', string='Pasos', copy=False,
        default=lambda self: self._default_hg_pack_step_ids())
    hg_labour_ids = fields.One2many(
        'pack.products', 'product_tmpl_id', string='Mano de obra', copy=False,
        domain=[('is_labour', '=', True)])

    @api.model
    def _default_hg_pack_step_ids(self):
        """Un pack creado desde «Packs web» empieza con todos los pasos, vacíos"""
        if not self.env.context.get('hg_web_pack'):
            return []
        return [
            (0, 0, {'step_id': step.id, 'sequence': (index + 1) * 10})
            for index, step in enumerate(self.env['hg.step'].search([]))
        ]

    def copy(self, default=None):
        # Sin hg_web_pack: los pasos son los del original, no los de un pack nuevo
        new = super(ProductTemplate, self.with_context(hg_web_pack=False)).copy(default)
        for step in self.hg_pack_step_ids:
            new_step = step.copy({'pack_id': new.id})
            products = step.line_ids.mapped('base_product_id')
            new.pack_products_ids.filtered(
                lambda l: not l.is_labour and l.base_product_id in products
            ).write({'hg_pack_step_id': new_step.id})
        return new
