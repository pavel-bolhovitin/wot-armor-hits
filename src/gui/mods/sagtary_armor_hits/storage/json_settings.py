"""JsonSettings: the user's settings from a JSON file."""
from __future__ import absolute_import, division, print_function

import json
import logging
import os
import re

from ..services.interfaces import Overlay, Saving

_logger = logging.getLogger(__name__)

# The settings on or off.
_FLAGS = ('debug', 'show_button_in_mods_menu', 'show_battle_timer_time', 'show_friendly_fire')


def _key(name):
    # The key of a setting in the file, as the mod before 2.0.0 wrote it: battle_modes is
    # battleModes.
    return re.sub('_([a-z])', lambda match: match.group(1).upper(), name)


class JsonSettings(object):
    """The settings: debug, show_button_in_mods_menu, show_battle_timer_time, show_friendly_fire,
    battle_modes ({group of modes: Saving}), armor_overlay (Overlay)."""

    def __init__(self, path, defaults):
        self._path = path
        self._defaults = defaults
        self.debug = defaults['debug']
        self.show_button_in_mods_menu = defaults['show_button_in_mods_menu']
        self.show_battle_timer_time = defaults['show_battle_timer_time']
        self.show_friendly_fire = defaults['show_friendly_fire']
        self.battle_modes = dict(defaults['battle_modes'])
        self.armor_overlay = defaults['armor_overlay']

    def load(self):
        """Read the file again.

        A missing file or value is the default. A wrong value is told in game.log and the old one
        stays. A file that is not the JSON of an object is a ValueError: the old settings stay.
        """
        data = {}
        if os.path.isfile(self._path):
            with open(self._path) as settings_file:
                data = json.load(settings_file)
        if not isinstance(data, dict):
            raise ValueError('%s is not a JSON object' % self._path)
        for name in _FLAGS:
            setattr(self, name, self._read(
                name, data, self._defaults, getattr(self, name), (False, True)))
        self.armor_overlay = self._read(
            'armor_overlay', data, self._defaults, self.armor_overlay, Overlay.ALL)
        groups = data.get(_key('battle_modes'), {})
        if not isinstance(groups, dict):
            self._tell_wrong('battle_modes', groups)
            return
        for group, saving in self.battle_modes.items():
            self.battle_modes[group] = self._read(
                group, groups, self._defaults['battle_modes'], saving, Saving.ALL)

    def save(self):
        """Write the settings into the file, over the one there."""
        folder = os.path.dirname(self._path)
        if folder and not os.path.isdir(folder):
            os.makedirs(folder)
        with open(self._path, 'w') as settings_file:
            json.dump({_key(name): value for name, value in self.to_dict().items()},
                      settings_file, indent=4, sort_keys=True)

    def to_dict(self):
        """Return the settings by their names, as JSON data."""
        return {'debug': self.debug, 'show_button_in_mods_menu': self.show_button_in_mods_menu,
                'show_battle_timer_time': self.show_battle_timer_time,
                'show_friendly_fire': self.show_friendly_fire, 'battle_modes': self.battle_modes,
                'armor_overlay': self.armor_overlay}

    def _read(self, name, data, defaults, old, choices):
        # The value of the name, one of the choices and of their type (1 is not true); the old
        # one in place of a wrong one.
        value = data.get(_key(name), defaults[name])
        if value in choices and isinstance(value, bool) == isinstance(old, bool):
            return value
        self._tell_wrong(name, value)
        return old

    def _tell_wrong(self, name, value):
        _logger.error('%s: %s cannot be %r', self._path, _key(name), value)
