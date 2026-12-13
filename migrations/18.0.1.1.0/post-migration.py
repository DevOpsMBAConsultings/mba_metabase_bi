# -*- coding: utf-8 -*-


def migrate(cr, version):
    """La clave de incrustación deja de guardarse en el Odoo del cliente."""
    cr.execute(
        "DELETE FROM ir_config_parameter WHERE key IN %s",
        (('mba_metabase_bi.metabase_secret_key', 'mba_metabase_bi.metabase_url'),),
    )
