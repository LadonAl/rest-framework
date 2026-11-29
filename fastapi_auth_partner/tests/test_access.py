# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.exceptions import AccessError
from odoo.tests import new_test_user, tagged

from odoo.addons.auth_partner.tests.common import CommonTestAuthPartner


@tagged("post_install", "-at_install")
class TestApiGroupAccess(CommonTestAuthPartner):
    """The API group only sees the authenticated partner and its auth partner.

    The user runs with the id of the authenticated partner in its context, as the
    endpoint does for a request. The user is in the API group only: on 20.0 the
    grants of all the groups of a user are added up, so a user that is also in
    another group (internal user, manager) has what that group gives too.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.api_user = new_test_user(
            cls.env,
            login="fastapi_auth_partner_api_user",
            groups="auth_partner.group_auth_partner_api",
        )

    def _as_api_user(self, records, partner=None):
        context = {"authenticated_partner_id": partner.id} if partner else {}
        return records.with_user(self.api_user).with_context(**context)

    def test_read_partner_is_restricted_to_the_authenticated_partner(self):
        partners = self.partner | self.other_partner
        visible = self._as_api_user(partners, self.partner).search(
            [("id", "in", partners.ids)]
        )
        self.assertEqual(visible, self.partner)
        with self.assertRaises(AccessError):
            self._as_api_user(self.other_partner, self.partner).read(["name"])

    def test_read_partner_without_authenticated_partner(self):
        partners = self.partner | self.other_partner
        self.assertFalse(
            self._as_api_user(partners).search([("id", "in", partners.ids)])
        )

    def test_read_auth_partner_is_restricted_to_the_authenticated_partner(self):
        auth_partners = self.auth_partner | self.other_auth_partner
        visible = self._as_api_user(auth_partners, self.partner).search(
            [("id", "in", auth_partners.ids)]
        )
        self.assertEqual(visible, self.auth_partner)
        with self.assertRaises(AccessError):
            self._as_api_user(self.other_auth_partner, self.partner).read(["login"])

    def test_read_auth_partner_without_authenticated_partner(self):
        auth_partners = self.auth_partner | self.other_auth_partner
        self.assertFalse(
            self._as_api_user(auth_partners).search([("id", "in", auth_partners.ids)])
        )

    def test_write_auth_partner(self):
        # the rule that restricts the API group on auth.partner is for reading only:
        # it does not limit writing
        for auth_partner in (self.auth_partner, self.other_auth_partner):
            self._as_api_user(auth_partner, self.partner).write({"mail_verified": True})
            self.assertTrue(auth_partner.mail_verified)

    def test_write_partner_denied(self):
        with self.assertRaises(AccessError):
            self._as_api_user(self.partner, self.partner).write({"name": "Changed"})

    def test_create_and_unlink_denied(self):
        with self.assertRaises(AccessError):
            self._as_api_user(self.env["res.partner"], self.partner).create(
                {"name": "New partner"}
            )
        with self.assertRaises(AccessError):
            self._as_api_user(self.partner, self.partner).unlink()
        with self.assertRaises(AccessError):
            self._as_api_user(self.auth_partner, self.partner).unlink()
        with self.assertRaises(AccessError):
            self._as_api_user(self.env["auth.partner"], self.partner).create(
                {
                    "partner_id": self.partner.id,
                    "directory_id": self.other_directory.id,
                    "password": "Super-secret$4",
                }
            )
