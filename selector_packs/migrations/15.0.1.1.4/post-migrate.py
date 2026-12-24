from odoo.tools import convert_file


def migrate(cr, version):
    """Carga los textos del presupuesto en los packs que ya existen"""
    convert_file(cr, 'selector_packs', 'data/11_textos_presupuesto.xml', {}, mode='init', noupdate=True, kind='data')
