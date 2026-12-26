"""Mods of other authors the page uses when they are installed: OpenWG Gameface, ModsList API."""
from __future__ import absolute_import, division, print_function

import importlib

import ResMgr


def _is_installed(module):
    # A mod is a module in the game's resources, as the client finds the mods (gui.mods).
    path = 'scripts/client/' + module.replace('.', '/')
    return any(ResMgr.isFile(path + ending)
               for ending in ('.pyc', '.py', '/__init__.pyc', '/__init__.py'))


def gf_mod_inject():
    """Return gf_mod_inject of OpenWG Gameface, None when it is not installed."""
    if not _is_installed('openwg_gameface'):
        return None
    return importlib.import_module('openwg_gameface').gf_mod_inject


def mods_list_api():
    """Return g_modsListApi of ModsList API, None when it is not installed."""
    if not _is_installed('gui.modsListApi'):
        return None
    return importlib.import_module('gui.modsListApi').g_modsListApi
