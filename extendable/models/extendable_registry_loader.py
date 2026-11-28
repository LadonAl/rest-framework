# Copyright 2022 ACSONE SA/NV
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl.html)

"""

Extendale classes Loader
========================

Load the extendable classes at the build of a registry.

"""

from odoo import api, models
from odoo.fields import Domain
from odoo.modules.module_graph import ModuleGraph

from extendable.registry import ExtendableClassesRegistry

from ..registry import _extendable_registries_database


class ExtendableRegistryLoader(models.AbstractModel):
    _name = "extendable.registry.loader"
    _description = "Extendable Registry Loader"

    def _register_hook(self):
        # This method is called by Odoo when the registry is built,
        # so in case the registry is rebuilt (cache invalidation, ...),
        # we have to to rebuild the extendable classes. We use a new
        # registry so we have an empty cache and we'll add extendable classes
        # in it.
        registry = self._init_global_registry()
        self.build_registry(registry)

    @api.model
    def _init_global_registry(self):
        registry = ExtendableClassesRegistry()
        _extendable_registries_database[self.env.cr.dbname] = registry
        return registry

    @api.model
    def build_registry(
        self,
        registry: ExtendableClassesRegistry,
        states: list[str] | None = None,
        exclude_addons: list[str] | None = None,
    ):
        if not states:
            states = ("installed", "to upgrade")
        # lookup all the installed (or about to be) addons and generate
        # the graph, so we can load the components following the order
        # of the addons' dependencies
        domain = Domain("state", "in", states)
        if exclude_addons:
            domain &= Domain("name", "not in", exclude_addons)
        modules = self.env["ir.module.module"].sudo().search_fetch(domain, ["name"])
        graph = ModuleGraph(self.env.cr)
        graph.extend(modules.mapped("name"))
        registry.init_registry([f"odoo.addons.{module.name}.*" for module in graph])
