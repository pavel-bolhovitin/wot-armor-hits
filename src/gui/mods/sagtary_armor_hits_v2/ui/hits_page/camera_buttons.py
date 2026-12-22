"""The camera's buttons in the scene bar, right of the overlay select: the shooter view's toggle
and the camera's reset (ui/hangar/shot.py).

The shooter view looks along the chosen hit's shell and shows the sight at the start of its way
instead of the shell's model; off, the camera looks at the way from aside. The reset flies the
camera to the view again, or back round the vehicle without a hit. The buttons are icons, their
names in tooltips: the reset's the client's text, the shooter view's the mod's (ui/texts.py).
Its script and style: components/CameraButtons/ of the page.
"""
from __future__ import absolute_import, division, print_function

from frameworks.wulf import ViewModel

from ..client_names import reset_text
from ..texts import text


class CameraButtonsModel(ViewModel):
    """View model of the buttons: whether the shooter view is on, the buttons' names; the
    commands onShooterView() of the toggle, onResetCamera() of the reset."""

    def __init__(self):
        super(CameraButtonsModel, self).__init__(properties=3, commands=2)

    def set_buttons(self, is_shooter_view, shooter_view_label, reset_label):
        """Put the values in place of those shown."""
        with self.transaction():
            self._setBool(0, is_shooter_view)
            self._setString(1, shooter_view_label)
            self._setString(2, reset_label)

    def set_shooter_view(self, is_on):
        """Show the shooter view on or off."""
        self._setBool(0, is_on)

    def _initialize(self):
        super(CameraButtonsModel, self)._initialize()
        self._addBoolProperty('isShooterView', False)
        self._addStringProperty('shooterViewLabel', '')
        self._addStringProperty('resetLabel', '')
        self.onShooterView = self._addCommand('onShooterView')
        self.onResetCamera = self._addCommand('onResetCamera')


class CameraButtonsPresenter(object):
    """Shows the buttons in their model and passes their commands to the hangar
    (ui.hangar.scene.HangarScene)."""

    def __init__(self, model, scene):
        self._model = model
        self._scene = scene

    def show(self):
        """Show the buttons, the shooter view as the hangar has it."""
        self._model.set_buttons(self._scene.is_shooter_view, text('shooter_view'), reset_text())

    def toggle_shooter_view(self, *args):
        """The command onShooterView(): turn the shooter view over."""
        self._scene.set_shooter_view(not self._scene.is_shooter_view)
        self._model.set_shooter_view(self._scene.is_shooter_view)

    def reset_camera(self, *args):
        """The command onResetCamera(): fly the camera to the view."""
        self._scene.reset_camera()
