"""JsonSettings: the user's settings from a JSON file."""
from __future__ import absolute_import, division, print_function

import json
import os

from ..services.interfaces import Saving


class JsonSettings(object):
    """The settings: debug and battle_modes ({group of modes: Saving})."""

    def __init__(self, path, defaults):
        self._path = path
        self._defaults = defaults
        self.debug = defaults['debug']
        self.battle_modes = dict(defaults['battle_modes'])

    def load(self):
        """Read the file again.

        A missing file or value is the default, a wrong one a ValueError: the old settings stay.
        """
        data = {}
        if os.path.isfile(self._path):
            with open(self._path) as settings_file:
                data = json.load(settings_file)
        debug = data.get('debug', self._defaults['debug'])
        if not isinstance(debug, bool):
            raise ValueError('%s: debug is %r, not true or false' % (self._path, debug))
        battle_modes = dict(self._defaults['battle_modes'], **data.get('battle_modes', {}))
        for group, saving in battle_modes.items():
            if saving not in Saving.ALL:
                raise ValueError('%s: battle_modes.%s is %r, not one of %s' % (
                    self._path, group, saving, ', '.join(Saving.ALL)))
        self.debug = debug
        self.battle_modes = battle_modes

    def to_dict(self):
        """Return the settings as JSON data."""
        return {'debug': self.debug, 'battle_modes': self.battle_modes}
