# Copyright 2024 Akretion (http://www.akretion.com).
# @author Florian Mounier <florian.mounier@akretion.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from contextlib import contextmanager
from typing import Any

from odoo.tests.common import TransactionCase

from odoo.addons.mail.tests.common import MockEmail


def create_demo_directory(env):
    """Create the directory of the demo data, which is not installed by default"""
    return env["auth.directory"].create(
        {
            "name": "Demo Auth Directory",
            "reset_password_template_id": env.ref(
                "auth_partner.email_reset_password"
            ).id,
            "set_password_template_id": env.ref("auth_partner.email_set_password").id,
            "validate_email_template_id": env.ref(
                "auth_partner.email_validate_email"
            ).id,
        }
    )


class CommonTestAuthPartner(TransactionCase, MockEmail):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(
            context=dict(
                cls.env.context,
                queue_job__no_delay=True,
                tracking_disable=True,
            )
        )

        cls.partner = cls.env["res.partner"].create(
            {"name": "Demo auth partner", "email": "partner-auth@example.org"}
        )
        cls.other_partner = cls.partner.copy(
            {"name": "Other Partner", "email": "other-partner-auth@example.org"}
        )
        cls.directory = create_demo_directory(cls.env)
        cls.directory.impersonating_user_ids = cls.env.ref("base.user_admin")
        cls.auth_partner = cls.env["auth.partner"].create(
            {
                "partner_id": cls.partner.id,
                "directory_id": cls.directory.id,
                "password": "Super-secret$1",
            }
        )

        cls.other_auth_partner = cls.env["auth.partner"].create(
            {
                "login": cls.other_partner.email,
                "password": "Super-secret3",
                "directory_id": cls.directory.id,
                "partner_id": cls.other_partner.id,
            }
        )
        cls.other_directory = cls.directory.copy({"name": "Other Directory"})

    @contextmanager
    def new_mails(self):
        mailmail = self.env["mail.mail"]

        class MailsProxy(mailmail.__class__):
            _register = False
            __slots__ = ["_prev", "__weakref__"]

            def __init__(self, env, ids, prefetch_ids):
                super().__init__(env, ids, prefetch_ids)
                object.__setattr__(self, "_prev", mailmail.search([]))

            def __getattribute__(self, name: str) -> Any:
                mails = mailmail.search([]) - object.__getattribute__(self, "_prev")
                return object.__getattribute__(mails, name)

        new_mails = MailsProxy(self.env, [], [])
        with self.mock_mail_gateway():
            yield new_mails

    @contextmanager
    def assert_no_new_mail(self):
        with self.new_mails() as new_mails:
            yield
        self.assertFalse(new_mails)
