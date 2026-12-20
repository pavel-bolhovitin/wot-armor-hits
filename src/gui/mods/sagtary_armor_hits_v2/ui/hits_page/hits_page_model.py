"""HitsPageModel: the page's view model, a view model of each component in it."""
from __future__ import absolute_import, division, print_function

from frameworks.wulf import ViewModel

from .battle_selector import BattleSelectorModel
from .hits_panel import HitsPanelModel
from .scene import SceneModel
from .settings_menu import SettingsMenuModel


class HitsPageModel(ViewModel):
    """window.model of the page: model.battleSelector, model.hitsPanel, model.settingsMenu,
    model.scene."""

    def __init__(self):
        super(HitsPageModel, self).__init__(properties=4)

    @property
    def battle_selector(self):
        """The battle selector's view model."""
        return self._getViewModel(0)

    @property
    def hits_panel(self):
        """The hits panel's view model."""
        return self._getViewModel(1)

    @property
    def settings_menu(self):
        """The settings menu's view model."""
        return self._getViewModel(2)

    @property
    def scene(self):
        """The 3D scene's view model."""
        return self._getViewModel(3)

    def _initialize(self):
        super(HitsPageModel, self)._initialize()
        self._addViewModelProperty('battleSelector', BattleSelectorModel())
        self._addViewModelProperty('hitsPanel', HitsPanelModel())
        self._addViewModelProperty('settingsMenu', SettingsMenuModel())
        self._addViewModelProperty('scene', SceneModel())
