from odoo.tools import convert_file


def migrate(cr, version):
    """Carga los importes de los packs en registros que ya existen: con noupdate, -u no los toca"""
    convert_file(cr, 'selector_packs', 'data/08_conceptos_pack.xml', {}, mode='init', noupdate=True, kind='data')
