from odoo.tools import convert_file


def migrate(cr, version):
    """Carga productos y opciones de los packs en registros que ya existen: con noupdate, -u no los toca"""
    # Los packs que ya se veían en la web se siguen viendo, también los creados a mano
    cr.execute("UPDATE hg_pack SET is_published = true WHERE active")

    # Productos que cambian de nombre: sin esto conservarían las traducciones del anterior.
    # Las nuevas se cargan de i18n/*.po justo después de la migración
    cr.execute("""
        DELETE FROM ir_translation t USING ir_model_data d
         WHERE t.type = 'model' AND t.name = 'product.template,name' AND t.res_id = d.res_id
           AND d.module = 'selector_packs' AND d.model = 'product.template'
           AND d.name IN ('grifo_kappa', 'inodoro_sanitario')
    """)
    convert_file(cr, 'selector_packs', 'data/09_opciones_pack.xml', {}, mode='init', noupdate=True, kind='data')
