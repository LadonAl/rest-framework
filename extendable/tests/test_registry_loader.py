# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl.html)

from unittest import mock

from odoo.tests.common import TransactionCase, tagged

from extendable.registry import ExtendableClassesRegistry

from ..registry import _extendable_registries_database


# the global registry is built by _register_hook, once every module is loaded
@tagged("post_install", "-at_install")
class TestExtendableRegistryLoader(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.loader = cls.env["extendable.registry.loader"]
        cls.installed = cls.env["ir.module.module"].search(
            [("state", "=", "installed")]
        )

    def _build_registry(self, **kwargs):
        with mock.patch.object(ExtendableClassesRegistry, "init_registry") as init:
            self.loader.build_registry(ExtendableClassesRegistry(), **kwargs)
        return init.call_args.args[0]

    def test_registry_built_on_load(self):
        self.assertIn(self.env.cr.dbname, _extendable_registries_database)

    def test_build_registry(self):
        matchings = self._build_registry()
        self.assertEqual(matchings[0], "odoo.addons.base.*")
        self.assertEqual(
            set(matchings),
            {f"odoo.addons.{name}.*" for name in self.installed.mapped("name")},
        )

    def test_build_registry_exclude_addons(self):
        leaf = self.installed.filtered(
            lambda module: not module.downstream_dependencies() & self.installed
        )[:1]
        matchings = self._build_registry(exclude_addons=[leaf.name])
        self.assertNotIn(f"odoo.addons.{leaf.name}.*", matchings)
        self.assertEqual(len(matchings), len(self.installed) - 1)
