from __future__ import annotations

import importlib
import pkgutil
from pathlib import Path

from mgixlab.components._base import ComponentBundle, PortSpec

_BUNDLE_CACHE: dict[str, ComponentBundle] | None = None


def discover_component_bundles(reload: bool = False) -> dict[str, ComponentBundle]:
    """Auto-import every component subpackage under mgixlab.components and collect bundles."""
    global _BUNDLE_CACHE
    if _BUNDLE_CACHE is not None and not reload:
        return _BUNDLE_CACHE

    bundles: dict[str, ComponentBundle] = {}
    pkg_dir = Path(__file__).resolve().parent

    for module_info in sorted(pkgutil.iter_modules([str(pkg_dir)]), key=lambda m: m.name):
        if module_info.name.startswith("_"):
            continue
        mod = importlib.import_module(f"mgixlab.components.{module_info.name}")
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
