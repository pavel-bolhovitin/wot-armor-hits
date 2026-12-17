"""Armor Hits by Sagtary, version 2: the entry point the game loads beside version 1.

The code is in the gui.mods.sagtary_armor_hits_v2 package. An error out of the import or of init()
would close the client, one out of fini() would stop the other mods' fini(): here they all end in
game.log.
"""
from __future__ import absolute_import, division, print_function

import logging

__version__ = '2.0.0'

_logger = logging.getLogger(__name__)

try:
    from gui.mods.sagtary_armor_hits_v2.app import App
    _app = App(__version__)
except Exception:
    _logger.exception('import failed: the mod is off')
    _app = None


def init():
    """Start the mod, whole or not at all."""
    if _app is None:
        return
    try:
        _app.start()
    except Exception:
        _logger.exception('init failed: the mod is off')
        fini()


def fini():
    """Stop the mod."""
    if _app is None:
        return
    try:
        _app.stop()
    except Exception:
        _logger.exception('fini failed')
