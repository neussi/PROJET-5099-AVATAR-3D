"""Activation de MPFB dans une session Blender d'arrière-plan isolée."""

import importlib
import sys
from pathlib import Path
from unittest.mock import patch


def activer_mpfb(dossier: Path) -> bool:
    """Active MPFB avec un état temporaire et lit le pack installé à son emplacement réel."""
    import addon_utils
    import bpy

    for depot in bpy.context.preferences.extensions.repos:
        if not depot.enabled or not (Path(depot.directory) / "mpfb" / "__init__.py").is_file():
            continue
        module = f"bl_ext.{depot.module}.mpfb"
        break
    else:
        return False

    if module in sys.modules and addon_utils.check(module)[1]:
        return True
    sys.dont_write_bytecode = True
    addons = bpy.context.preferences.addons
    if module not in addons:
        # MPFB consulte ses valeurs par défaut lors de l'import des services.
        addons.new().module = module
    chemin_utilisateur = bpy.utils.resource_path
    chemin_extension = bpy.utils.extension_path_user
    donnees = Path(chemin_extension(module, create=False)) / "data"
    dossier.mkdir(parents=True, exist_ok=True)
    with (
        patch.object(bpy.utils, "resource_path",
                     lambda type_, *args, **kwargs: str(dossier) if type_ == "USER"
                     else chemin_utilisateur(type_, *args, **kwargs)),
        patch.object(bpy.utils, "extension_path_user",
                     lambda nom, *args, **kwargs: str(dossier / "mpfb") if nom == module
                     else chemin_extension(nom, *args, **kwargs)),
    ):
        if addon_utils.enable(module, default_set=False, refresh_handled=True) is None:
            raise RuntimeError("Impossible d'activer l'extension MPFB 2.")
    if donnees.is_dir():
        service = importlib.import_module(f"{module}.services.locationservice")
        service.LocationService._user_data = str(donnees)
    return True
