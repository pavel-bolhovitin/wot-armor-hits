"""JsonSettings: the user's settings from a JSON file."""
from __future__ import absolute_import, division, print_function

import json
import os

from ..services.interfaces import Saving


class JsonSettings(object):
    """The settings: debug, show_button_in_mods_menu, battle_modes ({group of modes: Saving})."""

    def __init__(self, path, defaults):
        self._path = path
        self._defaults = defaults
        self.debug = defaults['debug']
        self.show_button_in_mods_menu = defaults['show_button_in_mods_menu']
        self.battle_modes = dict(defaults['battle_modes'])

    def load(self):
        """Read the file again.

        A missing file or value is the default, a wrong one a ValueError: the old settings stay.
        """
        data = {}
        if os.path.isfile(self._path):
            with open(self._path) as settings_file:
                data = json.load(settings_file)
        debug = self._flag(data, 'debug')
        in_mods_menu = self._flag(data, 'show_button_in_mods_menu')
        battle_modes = dict(self._defaults['battle_modes'], **data.get('battle_modes', {}))
        for group, saving in battle_modes.items():
            if saving not in Saving.ALL:
                raise ValueError('%s: battle_modes.%s is %r, not one of %s' % (
                    self._path, group, saving, ', '.join(Saving.ALL)))
        self.debug = debug
        self.show_button_in_mods_menu = in_mods_menu
        self.battle_modes = battle_modes

    def to_dict(self):
        """Return the settings as JSON data."""
        return {'debug': self.debug, 'show_button_in_mods_menu': self.show_button_in_mods_menu,
                'battle_modes': self.battle_modes}

    def _flag(self, data, name):
        value = data.get(name, self._defaults[name])
        if not isinstance(value, bool):
            raise ValueError('%s: %s is %r, not true or false' % (self._path, name, value))
        return value
