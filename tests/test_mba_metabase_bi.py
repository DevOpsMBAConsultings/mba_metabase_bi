# -*- coding: utf-8 -*-
from unittest.mock import MagicMock, patch

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged

POST = 'odoo.addons.mba_metabase_bi.models.metabase_dashboard.requests.post'
URL = 'https://bi.example.com/embed/dashboard/abc'


@tagged('post_install', '-at_install')
class TestMbaMetabaseBi(TransactionCase):

    def setUp(self):
        super().setUp()
        params = self.env['ir.config_parameter'].sudo()
        params.set_param('mba_metabase_bi.signer_url', 'https://signer.example.com/')
        params.set_param('mba_metabase_bi.client_key', 'test-key')
        self.dashboard = self.env['metabase.dashboard'].create(
            {'name': 'Prueba', 'metabase_dashboard_id': 4})

    def test_signed_url(self):
        response = MagicMock(status_code=200)
        response.json.return_value = {'url': URL}
        with patch(POST, return_value=response) as post:
            info = self.dashboard.get_dashboard_embed_info()
        self.assertEqual(info['embed_url'], URL + '#bordered=false&titled=false')
        self.assertEqual(post.call_args.args[0], 'https://signer.example.com/v1/embed-url')
        self.assertEqual(post.call_args.kwargs['json'], {'dashboard_id': 4})

    def test_rejected(self):
        for status in (401, 403, 500, 302):
            with patch(POST, return_value=MagicMock(status_code=status)):
                with self.assertRaises(UserError):
                    self.dashboard.get_dashboard_embed_info()

    def test_https_required(self):
        self.env['ir.config_parameter'].sudo().set_param('mba_metabase_bi.signer_url', 'http://x')
        with patch(POST) as post, self.assertRaises(UserError):
            self.dashboard.get_dashboard_embed_info()
        post.assert_not_called()
