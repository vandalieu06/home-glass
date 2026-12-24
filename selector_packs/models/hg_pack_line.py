from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class HgPackLine(models.Model):
    _name = 'hg.pack.line'
    _description = 'Producto que se muestra en un paso del pack'
    _order = 'id'
    _rec_name = 'product_tmpl_id'

    pack_step_id = fields.Many2one('hg.pack.step', string='Paso', required=True, index=True, ondelete='cascade')
    pack_id = fields.Many2one(related='pack_step_id.pack_id', store=True, index=True, ondelete='cascade')
    product_tmpl_id = fields.Many2one('product.template', string='Producto', required=True, index=True,
                                      ondelete='restrict')
    product_value_ids = fields.Many2many('product.attribute.value', compute='_compute_product_value_ids',
                                         string='Opciones del producto')
    allowed_value_ids = fields.Many2many(
        'product.attribute.value', 'hg_pack_line_allowed_value_rel', string='Opciones que se ofrecen',
        help='Si no se marca ninguna de un atributo (color, medida...), se ofrecen todas las suyas.')
    default_value_ids = fields.Many2many(
        'product.attribute.value', 'hg_pack_line_default_value_rel', string='Marcadas de entrada',
        help='Opciones que el cliente encuentra ya elegidas. Una por atributo como máximo.')
    info_text = fields.Text(
        'Texto informativo', translate=True,
        help='Aviso que ve el cliente en la web junto al producto. Por ejemplo, que se elegirá más adelante.')

    _sql_constraints = [
        # La web guarda lo elegido por producto: repetido en dos pasos, compartirían opciones
        ('pack_product_uniq', 'unique(pack_id, product_tmpl_id)', 'Ese producto ya está en este pack.'),
    ]

    @api.depends('product_tmpl_id')
    def _compute_product_value_ids(self):
        for line in self:
            line.product_value_ids = line.product_tmpl_id.attribute_line_ids.value_ids

    @api.onchange('product_tmpl_id')
    def _onchange_product_tmpl_id(self):
        self.allowed_value_ids = self.default_value_ids = False

    @api.constrains('product_tmpl_id', 'allowed_value_ids', 'default_value_ids')
    def _check_values(self):
        for line in self:
            name = line.product_tmpl_id.name
            if (line.allowed_value_ids | line.default_value_ids) - line.product_value_ids:
                raise ValidationError(_('Hay opciones marcadas que «%s» no tiene.', name))
            defaults = line.default_value_ids
            if len(defaults) != len(defaults.attribute_id):
                raise ValidationError(_('Marca de entrada una sola opción por atributo en «%s».', name))
            offered = self.env['product.attribute.value'].union(*[
                line._get_offered_values(attribute_line) for attribute_line in line.product_tmpl_id.attribute_line_ids])
            if defaults - offered:
                raise ValidationError(_('En «%s» hay opciones marcadas de entrada que no se ofrecen.', name))

    def _get_offered_values(self, attribute_line):
        """Valores de un atributo del producto que se ofrecen en este pack"""
        self.ensure_one()
        return attribute_line.value_ids & self.allowed_value_ids or attribute_line.value_ids

    def _get_cheapest_variant(self):
        """Variante más barata de las que ofrece este pack, o vacío si no hay ninguna"""
        self.ensure_one()
        template = self.product_tmpl_id
        offered = self.env['product.template.attribute.value']
        cheapest = self.env['product.template.attribute.value']
        for attribute_line in template.attribute_line_ids:
            values = attribute_line.product_template_value_ids.filtered(
                lambda v: v.ptav_active and v.product_attribute_value_id in self._get_offered_values(attribute_line))
            offered |= values
            cheapest |= values.sorted('price_extra')[:1]
        variant = template._get_variant_for_combination(cheapest)
        if variant.active:
            return variant
        # Esa combinación no existe: hay que mirar todas las variantes, que pueden ser cientos
        variants = template.product_variant_ids.filtered(lambda v: v.product_template_attribute_value_ids <= offered)
        return variants.sorted('lst_price')[:1]
