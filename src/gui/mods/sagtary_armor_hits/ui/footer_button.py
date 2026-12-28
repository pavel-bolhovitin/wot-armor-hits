"""FooterButton: the button in the hangar footer, before the game menu button.

The view and its layout are the client's Gameface API: the layout is declared in
res/gui/gen_resources/sagtary_armor_hits.json, R.mods.sagtary_armor_hits.views.FooterButton.
The footer draws only its own children, so OpenWG Gameface (gf_mod_inject) loads the button's
script and style into the footer page, and the script puts the button before the menu button.
"""
from __future__ import absolute_import, division, print_function

import importlib
from functools import partial

from frameworks.wulf import ViewModel
from gui.impl.gen import R
from gui.impl.pub.view_component import ViewComponent

from ..game.error_boundary import error_boundary

# The name the button's script finds its view model by, and the button's script and style.
MODEL_NAME = 'SagtaryArmorHitsFooterButton'
_FILES = 'coui://gui/gameface/mods/sagtary_armor_hits/FooterButton/FooterButton'

# The footer of each hangar: the default one and those of the modes with a footer of their own.
FOOTERS = (
    ('gui.impl.lobby.page.lobby_footer', 'LobbyFooter'),
    ('comp7.gui.impl.lobby.page.lobby_footer', 'Comp7LobbyFooter'),
    ('comp7_light.gui.impl.lobby.page.lobby_footer', 'Comp7LightLobbyFooter'),
    ('last_stand.gui.impl.lobby.page.ls_lobby_footer', 'LSLobbyFooter'),
    ('battle_royale.gui.Scaleform.daapi.view.lobby.footer.battle_royale_lobby_footer',
     'BattleRoyaleLobbyFooter'),
)


class FooterButtonModel(ViewModel):
    """View model of the button: its title, description and click, and the inject model of
    OpenWG Gameface."""

    def __init__(self, gf_mod_inject):
        # ViewModel.__init__ calls _initialize, which needs it.
        self._gf_mod_inject = gf_mod_inject
        super(FooterButtonModel, self).__init__(properties=3, commands=1)

    def set_texts(self, title, description):
        """Set the button's title and description."""
        with self.transaction():
            self._setString(0, title)
            self._setString(1, description)

    def _initialize(self):
        super(FooterButtonModel, self)._initialize()
        self._addStringProperty('title', '')
        self._addStringProperty('description', '')
        self.on_click = self._addCommand('onClick')
        self._gf_mod_inject(self, MODEL_NAME, styles=[_FILES + '.css'], modules=[_FILES + '.js'])


class FooterButtonView(ViewComponent):
    """The button's view, a child of the footer."""

    def __init__(self, gf_mod_inject, title, description, on_click):
        super(FooterButtonView, self).__init__(
            layoutID=R.mods.sagtary_armor_hits.views.FooterButton(),
            model=partial(FooterButtonModel, gf_mod_inject))
        self._texts = (title, description)
        self._on_click = on_click

    def _getEvents(self):
        return ((self.getViewModel().on_click, self._click),)

    def _onLoading(self, *args, **kwargs):
        super(FooterButtonView, self)._onLoading(*args, **kwargs)
        self.getViewModel().set_texts(*self._texts)

    def _click(self, *args):
        self._on_click()


class FooterButton(object):
    """Adds the button's view to every footer when the footer makes its children."""

    def __init__(self, hooks, gf_mod_inject, title, description, on_click):
        self._hooks = hooks
        self._view_args = (gf_mod_inject, title, description, on_click)

    def start(self):
        """Listen to the footers. One that does not load or has no such method in this client is
        skipped, with its error in game.log: the others get the button and the mod starts."""
        for module, name in FOOTERS:
            error_boundary('add the button to %s' % name, self._listen)(module, name)

    def stop(self):
        """Stop adding the button: the footers made already keep it."""
        self._hooks.stop()

    def _listen(self, module, name):
        footer = getattr(importlib.import_module(module), name)
        self._hooks.listen(footer, '_initChildren', self._add_to)

    def _add_to(self, footer):
        footer.setChildView(R.mods.sagtary_armor_hits.views.FooterButton(),
                            FooterButtonView(*self._view_args))
