"""JsonSettings: the user's settings from a JSON file."""
from __future__ import absolute_import, division, print_function

import json
import os

from ..services.interfaces import Overlay, Saving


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

        A missing file or value is the default, a wrong one a ValueError: the old settings stay.
        """
        data = {}
        if os.path.isfile(self._path):
            with open(self._path) as settings_file:
                data = json.load(settings_file)
        debug = self._flag(data, 'debug')
        in_mods_menu = self._flag(data, 'show_button_in_mods_menu')
        timer_time = self._flag(data, 'show_battle_timer_time')
        friendly_fire = self._flag(data, 'show_friendly_fire')
        battle_modes = dict(self._defaults['battle_modes'], **data.get('battle_modes', {}))
        for group, saving in battle_modes.items():
            if saving not in Saving.ALL:
                raise ValueError('%s: battle_modes.%s is %r, not one of %s' % (
                    self._path, group, saving, ', '.join(Saving.ALL)))
        armor_overlay = data.get('armor_overlay', self._defaults['armor_overlay'])
        if armor_overlay not in Overlay.ALL:
            raise ValueError('%s: armor_overlay is %r, not one of %s' % (
                self._path, armor_overlay, ', '.join(Overlay.ALL)))
        self.debug = debug
        self.show_button_in_mods_menu = in_mods_menu
        self.show_battle_timer_time = timer_time
        self.show_friendly_fire = friendly_fire
        self.battle_modes = battle_modes
        self.armor_overlay = armor_overlay

    def save(self):
        """Write the settings into the file, over the one there."""
        folder = os.path.dirname(self._path)
        if folder and not os.path.isdir(folder):
            os.makedirs(folder)
        with open(self._path, 'w') as settings_file:
            json.dump(self.to_dict(), settings_file, indent=4, sort_keys=True)

    def to_dict(self):
        """Return the settings as JSON data."""
        return {'debug': self.debug, 'show_button_in_mods_menu': self.show_button_in_mods_menu,
                'show_battle_timer_time': self.show_battle_timer_time,
                'show_friendly_fire': self.show_friendly_fire, 'battle_modes': self.battle_modes,
                'armor_overlay': self.armor_overlay}

    def _flag(self, data, name):
        value = data.get(name, self._defaults[name])
        if not isinstance(value, bool):
            raise ValueError('%s: %s is %r, not true or false' % (self._path, name, value))
        return value
