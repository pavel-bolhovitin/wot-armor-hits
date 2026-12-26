"""The 3D scene behind the page's components: the hangar shows the vehicle of the chosen hit, the
target, with the hit's way on it, and no vehicle without a chosen hit; the armor overlay on it is
the one chosen in the overlay select (overlay_select.py), its penetration chance the chance of
the chosen hit's shot.
The mouse over the scene turns the camera (a drag) and zooms it (the wheel), as on the client's
pages (its SpaceInteractionPresenter). The scene's model has no values to show, only the commands
of the mouse. Its script and style: components/SceneInput/ of the page.
"""
from __future__ import absolute_import, division, print_function

from frameworks.wulf import ViewModel


class SceneModel(ViewModel):
    """View model of the scene, the client's commands of its mouse: onMoveSpace({dx, dy, dz}) of
    a drag (dx, dy in pixels) or a wheel step (dz), onMouseOver3dScene({isOver3dScene})."""

    def __init__(self):
        super(SceneModel, self).__init__(commands=2)

    def _initialize(self):
        super(SceneModel, self)._initialize()
        self.onMoveSpace = self._addCommand('onMoveSpace')
        self.onMouseOver3dScene = self._addCommand('onMouseOver3dScene')


class ScenePresenter(object):
    """Shows the chosen hit and the overlay in the hangar (ui.hangar.scene.HangarScene) and
    passes it the mouse."""

    def __init__(self, scene):
        self._scene = scene

    def show_hit(self, row):
        """Show the vehicle of the hit (queries.hit_rows.HitRow) with the hit on it, none when it
        is not known and without a hit (None): no hits shown; the overlay's penetration chance is
        of its shot."""
        if row is None:
            self._scene.show_vehicle(None)
            self._scene.show_shot(None, None)
            self._scene.set_shot(None, None, None)
            return
        self._scene.show_vehicle(row.target_vehicle_descriptor)
        self._scene.show_shot(row.scene, row.shell_kind)
        self._scene.set_shot(row.attacker_vehicle_descriptor, row.shell_kind, row.is_gold_shell)

    def show_overlay(self, overlay):
        """Show the armor overlay type (services.interfaces.Overlay) on the vehicle."""
        self._scene.show_overlay(overlay)

    def move(self, args):
        """The command onMoveSpace({dx, dy, dz})."""
        self._scene.move_camera(float(args['dx']), float(args['dy']), float(args['dz']))

    def hover(self, args):
        """The command onMouseOver3dScene({isOver3dScene})."""
        self._scene.set_mouse_over(bool(args['isOver3dScene']))
