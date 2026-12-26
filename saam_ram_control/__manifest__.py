{
    "name": "SAAM - Contrôle RAM",
    "summary": "Comparer les barrettes prévues par la nomenclature aux relevés avant expédition",
    "version": "20.0.1.1.0",
    "category": "Manufacturing",
    "author": "SAAM corp / Projet ERP",
    "license": "LGPL-3",
    "depends": ["base", "web", "mrp"],
    "data": [
        "security/groups.xml",
        "security/ir.access.csv",
        "report/certificate.xml",
        "views/control.xml",
    ],
    "assets": {
        "web.assets_backend": ["saam_ram_control/static/src/css/ram.css"],
    },
    "application": True,
    "installable": True,
    "post_init_hook": "post_init_hook",
}
