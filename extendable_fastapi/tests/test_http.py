# License LGPL-3.0 or later (http://www.gnu.org/licenses/LGPL).

import json
from unittest import mock

from odoo.tests.common import HttpCase, tagged

from .routers import demo_pydantic_router


@tagged("post_install", "-at_install")
class TestExtendableFastapiHttp(HttpCase):
    """Go through Odoo's request dispatching, not through the FastAPI test client.

    It is the dispatcher of this module that makes the extendable classes
    available while the request is processed.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["fastapi.endpoint"]._load_demo_data()
        cls.endpoint = cls.env["fastapi.endpoint"].create(
            {
                "name": "Extendable Fastapi Test Endpoint",
                "app": "demo",
                "demo_auth_method": "api_key",
                "root_path": "/extendable_fastapi_test",
                "user_id": cls.env.ref("fastapi.my_demo_app_user").id,
            }
        )
        cls.endpoint._handle_registry_sync()

    def _post(self, route, data):
        # the test routers are not attached to any endpoint by the module
        with mock.patch.object(
            type(self.env["fastapi.endpoint"]),
            "_get_fastapi_routers",
            return_value=[demo_pydantic_router],
        ):
            return self.url_open(
                f"{self.endpoint.root_path}{route}",
                data=json.dumps(data),
                headers={"Content-Type": "application/json"},
            )

    def test_extended_model_through_dispatcher(self):
        # `address` only exists on User because ExtendedUser extends it
        data = {"name": "Jean Dupont", "address": "Rue du Puits 12, 4000 Liege"}
        response = self._post("/post_user", data)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json(), {"total": 1, "items": [data]})

    def test_private_attributes_not_returned_through_dispatcher(self):
        data = {"name": "Jean Dupont", "address": "Rue du Puits 12", "password": "p"}
        response = self._post("/post_private_user", data)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(
            response.json(), {"name": "Jean Dupont", "address": "Rue du Puits 12"}
        )
