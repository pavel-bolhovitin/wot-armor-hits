"""HitsPageModel: the page's view model, a view model of each component in it."""
from __future__ import absolute_import, division, print_function

from frameworks.wulf import ViewModel

from .battle_selector import BattleSelectorModel
from .camera_buttons import CameraButtonsModel
from .hit_details import HitDetailsModel
from .hits_panel import HitsPanelModel
from .minimap import MinimapModel
from .overlay_select import OverlaySelectModel
from .scene import SceneModel
from .settings_menu import SettingsMenuModel


class HitsPageModel(ViewModel):
    """window.model of the page: model.battleSelector, model.hitsPanel, model.settingsMenu,
    model.scene, model.overlaySelect, model.cameraButtons, model.minimap,
    model.hitDetails; the command onClose() of Escape without an open menu."""

    def __init__(self):
        super(HitsPageModel, self).__init__(properties=8, commands=1)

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

    @property
    def overlay_select(self):
        """The overlay select's view model."""
        return self._getViewModel(4)

    @property
    def camera_buttons(self):
        """The camera buttons' view model."""
        return self._getViewModel(5)

    @property
    def minimap(self):
        """The minimap's view model."""
        return self._getViewModel(6)

    @property
    def hit_details(self):
        """The hit details' view model."""
        return self._getViewModel(7)

    def _initialize(self):
        super(HitsPageModel, self)._initialize()
        self._addViewModelProperty('battleSelector', BattleSelectorModel())
        self._addViewModelProperty('hitsPanel', HitsPanelModel())
        self._addViewModelProperty('settingsMenu', SettingsMenuModel())
        self._addViewModelProperty('scene', SceneModel())
        self._addViewModelProperty('overlaySelect', OverlaySelectModel())
        self._addViewModelProperty('cameraButtons', CameraButtonsModel())
        self._addViewModelProperty('minimap', MinimapModel())
        self._addViewModelProperty('hitDetails', HitDetailsModel())
        self.onClose = self._addCommand('onClose')
