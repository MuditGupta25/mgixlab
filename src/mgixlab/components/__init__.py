from __future__ import annotations

import importlib
import pkgutil
import sys
from pathlib import Path

from mgixlab.components._base import ComponentBundle, PortSpec

_BUNDLE_CACHE: dict[str, ComponentBundle] | None = None


def _iter_component_submodules() -> list[str]:
    names: set[str] = set()

    # 1. Standard package __path__ discovery (works for source trees and PyInstaller FrozenImporter)
    for module_info in pkgutil.iter_modules(__path__):
        if not module_info.name.startswith("_"):
            names.add(module_info.name)

    # 2. Direct filesystem directory scan fallback
    pkg_dir = Path(__file__).resolve().parent
    if pkg_dir.is_dir():
        for module_info in pkgutil.iter_modules([str(pkg_dir)]):
            if not module_info.name.startswith("_"):
                names.add(module_info.name)

    # 3. PyInstaller frozen TOC fallback (guarantees discovery inside --onefile PYZ archives)
    prefix = f"{__name__}."
    for finder in sys.meta_path:
        toc = getattr(finder, "toc", None)
        if toc:
            for mod_name in toc:
                if mod_name.startswith(prefix):
                    rest = mod_name[len(prefix):]
                    top_sub = rest.split(".", 1)[0]
                    if top_sub and not top_sub.startswith("_"):
                        names.add(top_sub)

    return sorted(names)


def discover_component_bundles(reload: bool = False) -> dict[str, ComponentBundle]:
    """Auto-import every component subpackage under mgixlab.components and collect bundles."""
    global _BUNDLE_CACHE
    if _BUNDLE_CACHE is not None and not reload:
        return _BUNDLE_CACHE

    bundles: dict[str, ComponentBundle] = {}

    for sub_name in _iter_component_submodules():
        mod = importlib.import_module(f"{__name__}.{sub_name}")
        exported = getattr(mod, "BUNDLES", None)
        if exported is None and hasattr(mod, "BUNDLE"):
            exported = [getattr(mod, "BUNDLE")]
        for bundle in exported or []:
            bundles[bundle.model_id] = bundle
            for alias in bundle.aliases:
                bundles[alias] = bundle

    _BUNDLE_CACHE = bundles
    return bundles


__all__ = ["ComponentBundle", "PortSpec", "discover_component_bundles"]
