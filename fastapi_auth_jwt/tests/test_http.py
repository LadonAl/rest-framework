# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

import time
from unittest import mock

import jwt

from odoo.tests import HttpCase, tagged
from odoo.tools import mute_logger

from .test_fastapi_auth_jwt import SECRET, VALIDATOR, router


@tagged("post_install", "-at_install")
class TestFastapiAuthJwtHttp(HttpCase):
    """Go through Odoo's request dispatching, not through the FastAPI test client."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["fastapi.endpoint"]._load_demo_data()
        cls.user = cls.env["res.users"].create(
            {"name": "JWT http user", "login": "fastapi_auth_jwt_http_user"}
        )
        cls.env["auth.jwt.validator"].create(
            {
                "name": VALIDATOR,
                "signature_type": "secret",
                "secret_algorithm": "HS256",
                "secret_key": SECRET,
                "audience": "fastapi-test",
                "issuer": "fastapi-test-issuer",
                "user_id_strategy": "static",
                "static_user_id": cls.user.id,
                "partner_id_strategy": "email",
                "partner_id_required": False,
            }
        )
        cls.endpoint = cls.env["fastapi.endpoint"].create(
            {
                "name": "Fastapi Auth JWT Test Endpoint",
                "app": "demo",
                "demo_auth_method": "api_key",
                "root_path": "/fastapi_auth_jwt_test",
                "user_id": cls.env.ref("fastapi.my_demo_app_user").id,
            }
        )
        cls.endpoint._handle_registry_sync()

    def _token(self, **claims):
        payload = {
            "aud": "fastapi-test",
            "iss": "fastapi-test-issuer",
            "exp": int(time.time()) + 300,
        }
        payload.update(claims)
        return jwt.encode(payload, SECRET, algorithm="HS256")

    def _get(self, path, token=None):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        # the test routes are not attached to any endpoint by the module
        with mock.patch.object(
            type(self.env["fastapi.endpoint"]),
            "_get_fastapi_routers",
            return_value=[router],
        ):
            return self.url_open(
                f"{self.endpoint.root_path}{path}", headers=headers, timeout=20
            )

    def test_payload(self):
        response = self._get("/payload", self._token(sub="abc"))
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["sub"], "abc")

    @mute_logger("odoo.http")  # the 401 is logged as a request error
    def test_missing_token(self):
        self.assertEqual(self._get("/payload").status_code, 401)

    @mute_logger("odoo.http")
    def test_bad_token(self):
        self.assertEqual(
            self._get("/payload", self._token(iss="someone-else")).status_code, 401
        )

    def test_env_runs_as_validator_user(self):
        response = self._get("/env", self._token())
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["uid"], self.user.id)
