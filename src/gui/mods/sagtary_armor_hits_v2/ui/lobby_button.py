"""LobbyButton: the button in the hangar that opens the page.

- ModsList API installed and the setting show_button_in_mods_menu on: an entry of its mods list.
- Else OpenWG Gameface installed: a button in the hangar footer. ModsList API needs it itself.
- Else no button.
"""
from __future__ import absolute_import, division, print_function

from .footer_button import FooterButton
from .optional_mods import gf_mod_inject, mods_list_api
from .texts import NAME, text

# The id of the entry of the mods list, and its icon: the footer button's too (FooterButton.css);
# version 1 has its own beside it, icon.png.
MODS_LIST_ID = 'sagtary_armor_hits_v2'
ICON = 'gui/maps/sagtary_armor_hits/icon_v2.png'


class ModsListEntry(object):
    """The entry of the mods list of ModsList API (Aslain's Mod Menu shows it too)."""

    def __init__(self, api, title, description, on_click):
        self._api = api
        self._title = title
        self._description = description
        self._on_click = on_click

    def start(self):
        """Add the entry."""
        self._api.addModification(
            id=MODS_LIST_ID, name=self._title, description=self._description, icon=ICON,
            enabled=True, login=False, lobby=True, callback=self._on_click)

    def stop(self):
        """Take the entry out."""
        self._api.removeModification(MODS_LIST_ID)


class LobbyButton(object):
    """The entry of the mods list or the footer button, by the mods installed."""

    def __init__(self, hooks, on_click):
        self._hooks = hooks
        self._on_click = on_click
        self._button = None

    def start(self, in_mods_menu):
        """Show the button; return where: 'mods_list', 'footer' or None, without both mods."""
        api = mods_list_api() if in_mods_menu else None
        description = text('description')
        if api is not None:
            self._button = ModsListEntry(api, NAME, description, self._on_click)
            place = 'mods_list'
        else:
            inject = gf_mod_inject()
            if inject is None:
                return None
            self._button = FooterButton(self._hooks, inject, NAME, description, self._on_click)
            place = 'footer'
        self._button.start()
        return place

    def stop(self):
        """Take the button out."""
        if self._button is not None:
            self._button.stop()
            self._button = None
