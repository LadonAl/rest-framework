# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.addons.auth_partner.tests.common import create_demo_directory


def create_demo_endpoint(env, directory=None):
    """Create the endpoint of the demo data, which is not installed by default"""
    env["fastapi.endpoint"]._load_demo_data()
    user = env.ref("fastapi.my_demo_app_user")
    user.group_ids += env.ref("auth_partner.group_auth_partner_api")
    return env["fastapi.endpoint"].create(
        {
            "name": "Fastapi Auth Partner Demo Endpoint",
            "app": "demo",
            "root_path": "/fastapi_auth_partner_demo",
            "demo_auth_method": "auth_partner",
            "user_id": user.id,
            "directory_id": (directory or create_demo_directory(env)).id,
            "public_api_url": "https://api.example.com/",
            "public_url": "https://www.example.com/",
        }
    )
