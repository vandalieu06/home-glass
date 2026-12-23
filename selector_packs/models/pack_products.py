from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class PackProducts(models.Model):
    _inherit = 'pack.products'

    # copy=False: al duplicar un pack, product.template.copy() asigna los pasos nuevos
    hg_pack_step_id = fields.Many2one('hg.pack.step', string='Paso', index=True, ondelete='cascade', copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        # Desde la pantalla de pasos solo llega el paso; el pack es el suyo
        for vals in vals_list:
            if vals.get('hg_pack_step_id') and not vals.get('product_tmpl_id'):
                vals['product_tmpl_id'] = self.env['hg.pack.step'].browse(vals['hg_pack_step_id']).pack_id.id
        return super().create(vals_list)

    @api.constrains('hg_pack_step_id', 'base_product_id', 'product_tmpl_id')
    def _check_hg_unique_product(self):
        # La web guarda lo elegido por producto: repetido en dos pasos, compartirían opciones
        for line in self.filtered('hg_pack_step_id'):
            if line.hg_pack_step_id.pack_id != line.product_tmpl_id:
                raise ValidationError(_('El paso y el producto deben ser del mismo pack.'))
            repeated = self.search_count([
                ('id', '!=', line.id),
                ('product_tmpl_id', '=', line.product_tmpl_id.id),
                ('base_product_id', '=', line.base_product_id.id),
                ('hg_pack_step_id', '!=', False),
            ])
            if repeated:
                raise ValidationError(_('«%s» ya está en este pack.') % line.base_product_id.name)
