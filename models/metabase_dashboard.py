# -*- coding: utf-8 -*-
import logging

import requests

from odoo import fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class MetabaseDashboard(models.Model):
    _name = 'metabase.dashboard'
    _description = 'Tablero de Metabase BI'
    _order = 'sequence, id'

    name = fields.Char(string="Nombre del Tablero", required=True)
    sequence = fields.Integer(string="Secuencia", default=10)
    metabase_dashboard_id = fields.Integer(
        string="ID del Dashboard en Metabase",
        required=True,
        help="ID numérico del Dashboard en Metabase (ej. 3 para Performance, 4 para Inventario, etc.)"
    )
    description = fields.Text(string="Descripción de Negocio")
    active = fields.Boolean(string="Activo", default=True)
    theme = fields.Selection([
        ('transparent', 'Transparente / Claro'),
        ('night', 'Modo Oscuro (Dark)'),
    ], string="Tema Visual", default='transparent')
    bordered = fields.Boolean(string="Mostrar Bordes", default=False)
    titled = fields.Boolean(string="Mostrar Título de Metabase", default=False)
    lock_company_id = fields.Boolean(
        string="Filtrar por Compañía Activa",
        default=False,
        help="Envía el ID de la compañía actual de Odoo como parámetro 'company_id' bloqueado al firmador."
    )

    user_ids = fields.Many2many(
        'res.users',
        'metabase_dashboard_user_rel',
        'dashboard_id',
        'user_id',
        string="Usuarios Autorizados",
        help="Usuarios con permiso para ver este tablero. Si se deja vacío junto con los Grupos, el tablero será visible para todos los usuarios internos."
    )
    group_ids = fields.Many2many(
        'res.groups',
        'metabase_dashboard_group_rel',
        'dashboard_id',
        'group_id',
        string="Grupos de Seguridad Autorizados",
        help="Grupos de Odoo cuyos miembros podrán ver este tablero."
    )

    def _request_embed_url(self):
        """Pide al firmador de MBA la URL firmada de este tablero."""
        self.ensure_one()
        IrConfig = self.env['ir.config_parameter'].sudo()
        signer_url = (IrConfig.get_param('mba_metabase_bi.signer_url') or '').strip().rstrip('/')
        client_key = (IrConfig.get_param('mba_metabase_bi.client_key') or '').strip()
        if not signer_url or not client_key:
            raise UserError(_("Falta la dirección del firmador o la llave del cliente en Ajustes > Metabase BI."))
        if not signer_url.startswith('https://'):
            raise UserError(_("La dirección del firmador debe empezar por https://"))

        dashboard_id = self.metabase_dashboard_id
        payload = {"dashboard_id": dashboard_id}
        if self.lock_company_id:
            payload["params"] = {"company_id": self.env.company.id}
        try:
            response = requests.post(
                f"{signer_url}/v1/embed-url",
                json=payload,
                headers={"Authorization": f"Bearer {client_key}"},
                timeout=10,
                allow_redirects=False,
            )
        except requests.RequestException:
            _logger.warning("No hay respuesta del firmador", exc_info=True)
            raise UserError(_("No se pudo conectar con el firmador de Metabase."))

        if response.status_code != 200:
            _logger.warning("El firmador respondió %s para el dashboard %s", response.status_code, dashboard_id)
            if response.status_code == 401:
                raise UserError(_("La llave del cliente no es válida."))
            if response.status_code == 403:
                raise UserError(_("Este tablero no está disponible para su empresa."))
            raise UserError(_("El firmador de Metabase devolvió un error."))

        try:
            url = response.json()['url']
        except (ValueError, KeyError, TypeError):
            url = None
        if not isinstance(url, str) or not url.startswith('https://'):
            raise UserError(_("El firmador de Metabase devolvió una respuesta no válida."))
        return url

    def get_dashboard_embed_info(self):
        """Método RPC invocado por el cliente web Owl para obtener la URL firmada lista."""
        self.ensure_one()
        signed_url = self._request_embed_url()

        url_hash_parts = []
        if not self.bordered:
            url_hash_parts.append("bordered=false")
        if not self.titled:
            url_hash_parts.append("titled=false")
        if self.theme == 'night':
            url_hash_parts.append("theme=night")

        hash_str = ("#" + "&".join(url_hash_parts)) if url_hash_parts else ""
        embed_url = f"{signed_url}{hash_str}"

        # Obtener lista de todos los tableros activos para el selector superior
        all_dashboards = self.search([('active', '=', True)]).read(['id', 'name', 'metabase_dashboard_id'])

        return {
            'embed_url': embed_url,
            'dashboard_name': self.name,
            'current_id': self.id,
            'dashboards': all_dashboards,
        }

    def action_open_dashboard(self):
        """Acción de ventana para abrir el componente Owl con este tablero cargado."""
        self.ensure_one()
        return {
            'type': 'ir.actions.client',
            'tag': 'metabase_dashboard_client_action',
            'name': self.name,
            'params': {
                'dashboard_id': self.id,
            },
        }
