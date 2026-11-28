# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.exceptions import AccessError
from odoo.tests import new_test_user

from .common import CommonTestAuthPartner

OPERATIONS = ("read", "write", "create", "unlink")


class TestAccess(CommonTestAuthPartner):
    """What each group of the module may do on each model, whatever the records.

    The record domain of the API group is not tested here: it is added by
    the modules that implement an API on top of this one (see
    fastapi_auth_partner), so the records it can read depend on what is installed.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.api_user = new_test_user(
            cls.env,
            login="auth_partner_api_user",
            groups="auth_partner.group_auth_partner_api",
        )
        cls.manager_user = new_test_user(
            cls.env,
            login="auth_partner_manager_user",
            groups="auth_partner.group_auth_partner_manager",
        )

    def assert_operations(self, user, model, allowed):
        for operation in OPERATIONS:
            with self.subTest(user=user.login, model=model, operation=operation):
                self.assertEqual(
                    self.env[model].with_user(user).has_access(operation),
                    operation in allowed,
                )

    def test_api_group(self):
        self.assert_operations(self.api_user, "auth.partner", ("read", "write"))
        self.assert_operations(self.api_user, "res.partner", ("read",))
        for model in (
            "auth.directory",
            "wizard.auth.partner.reset.password",
            "wizard.auth.partner.force.set.password",
        ):
            self.assert_operations(self.api_user, model, ())

    def test_manager_group(self):
        self.assert_operations(self.manager_user, "auth.partner", OPERATIONS)
        self.assert_operations(self.manager_user, "auth.directory", ("read",))
        for model in (
            "wizard.auth.partner.reset.password",
            "wizard.auth.partner.force.set.password",
        ):
            self.assert_operations(self.manager_user, model, OPERATIONS)

    def test_api_group_write_auth_partner(self):
        # the rows of the API group let it write any auth.partner
        for auth_partner in (self.auth_partner, self.other_auth_partner):
            auth_partner.with_user(self.api_user).write({"mail_verified": True})
            self.assertTrue(auth_partner.mail_verified)

    def test_api_group_cannot_create_nor_delete(self):
        with self.assertRaises(AccessError):
            self.env["auth.partner"].with_user(self.api_user).create(
                {
                    "partner_id": self.partner.id,
                    "directory_id": self.other_directory.id,
                    "password": "Super-secret$4",
                }
            )
        with self.assertRaises(AccessError):
            self.auth_partner.with_user(self.api_user).unlink()
