{
    'name': 'Home Glass Selector Packs',
    'version': '15.0.1.1.0',
    'depends': ['base', 'web', 'website', 'product', 'product_combo_pack', 'crm', 'sale', 'portal'],
    'author': 'GSATEK',
    'category': 'Customizations',
    'description': """
        Modulo personalizado para la gestion de packs de reformas
    """,
    'license': 'GPL-3',
    'data': [
        'security/ir.model.access.csv',
        'data/00_pasos.xml',
        'data/01_atributos.xml',
        'data/02_mamparas.xml',
        'data/03_platos_ducha.xml',
        'data/04_muebles_bano_fase1.xml',
        'data/05_productos_simples.xml',
        'data/06_pack_reforma.xml',
        'data/07_limpieza_menus.xml',
        'views/templates.xml',
        'views/product_pack_views.xml',
        'views/website_pages.xml',
        'views/report_views.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'selector_packs/static/src/css/selector.css',
            'selector_packs/static/src/css/website.css',
            'selector_packs/static/src/js/selector.js',
        ],
    },
}
