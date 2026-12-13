# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    metabase_signer_url = fields.Char(
        string="Dirección del firmador",
        config_parameter="mba_metabase_bi.signer_url",
        help="URL HTTPS del firmador de MBA Consultings. La usa el servidor de Odoo.",
    )
    metabase_client_key = fields.Char(
        string="Llave del cliente",
        config_parameter="mba_metabase_bi.client_key",
        help="Llave entregada por MBA Consultings para esta empresa.",
    )
