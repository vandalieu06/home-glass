from odoo.tools import convert_file


def migrate(cr, version):
    """Crea los packs Premium y Premium Plus y coloca los integrales detrás"""
    convert_file(cr, 'selector_packs', 'data/10_packs_premium.xml', {}, mode='init', noupdate=True, kind='data')
