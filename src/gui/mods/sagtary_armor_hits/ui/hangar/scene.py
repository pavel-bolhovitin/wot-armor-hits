"""HangarScene: the 3D hangar while the page is open.

The page's lobby state opens it when it is entered and closes it when it is left: the page's view
closes about 0.5 s later, and the main page would show the scene of the page meanwhile. The
hangar stays as the main page shows it; while the scene is open its camera is free and still
(camera.py), it shows the vehicle the page asks for (vehicle.py), at first its own one, the
armor overlay on it (armor.py), at first none, the armor under the mouse in a tooltip
(armor_tooltip.py), and the chosen hit on it (shot.py): its way, the camera's view of it, the
armor its shell met.
Closing it puts the camera back, takes the overlay, the tooltip and the way off and shows the
hangar's own vehicle again. What the page asks for while the scene is closed (its view after the
state was left) changes nothing. The shooter view stays on or off while the client runs.
"""
from __future__ import absolute_import, division, print_function

from ...game.error_boundary import error_boundary
from .armor import HangarArmor
from .armor_tooltip import HangarArmorTooltip
from .camera import HangarCamera
from .shot import HangarShot
from .vehicle import HangarVehicle


class HangarScene(object):
    """The hangar's camera, vehicle, armor overlay and hit, the page's while the scene is
    open."""

    def __init__(self):
        self._camera = HangarCamera()
        self._vehicle = HangarVehicle()
        self._armor = HangarArmor()
        self._armor_tooltip = HangarArmorTooltip(self._armor)
        self._shot = HangarShot(self._camera, self._armor)
        self._is_open = False

    @property
    def is_shooter_view(self):
        """Whether the camera looks along the chosen hit's shell."""
        return self._shot.is_shooter_view

    @property
    def hit_armor(self):
        """The armor the chosen hit's shell met (hit_armor.HitArmor); None until it is found."""
        return self._shot.armor

    def follow_hit_armor(self, on_armor):
        """Call on_armor() when hit_armor is found, until the scene is closed."""
        if self._is_open:
            self._shot.follow_armor(on_armor)

    def open(self):
        """Set the camera free and still, follow the vehicle with the armor overlay, its tooltip
        and the hit."""
        self._is_open = True
        self._camera.free()
        self._armor.turn_on()
        self._armor_tooltip.turn_on()
        self._shot.open()

    def close(self):
        """Put the camera back, take the overlay, its tooltip and the way off, show the hangar's
        own vehicle, each one also when another one fails; the vehicle last, as the others follow
        its changes while the scene is open."""
        self._is_open = False
        error_boundary('HangarScene: put the camera back', self._camera.restore)()
        error_boundary('HangarScene: take the tooltip off', self._armor_tooltip.turn_off)()
        error_boundary('HangarScene: take the overlay off', self._armor.turn_off)()
        error_boundary('HangarScene: take the way off', self._shot.close)()
        error_boundary('HangarScene: show the own vehicle', self._vehicle.show_own)()

    def show_vehicle(self, vehicle_descriptor):
        """Show the vehicle of the compact descriptor (hex); None: no vehicle."""
        if self._is_open:
            self._vehicle.show(vehicle_descriptor)

    def show_shot(self, scene, shell_kind):
        """Show the hit (queries.hit_scene.HitScene) of the shell kind (a name of
        SHELL_TYPES_LIST, None when not known) on the vehicle shown; scene None: no hit."""
        if self._is_open:
            self._shot.show(scene, shell_kind, self._vehicle.shown_type_cd)

    def show_overlay(self, overlay):
        """Show the armor overlay type (services.interfaces.Overlay) on the vehicle."""
        if self._is_open:
            self._armor.show(overlay)

    def set_shot(self, vehicle_descriptor, shell_kind, is_gold):
        """Set the shot of the overlay's penetration chance, the one of a hit: the attacker's
        vehicle (compact descriptor, hex), the shell kind (a name of SHELL_TYPES_LIST), premium
        or not; each one None when not known."""
        if self._is_open:
            self._armor.set_shot(vehicle_descriptor, shell_kind, is_gold)

    def set_shooter_view(self, is_on):
        """Turn the shooter view on or off: the camera flies to the hit's view."""
        if self._is_open:
            self._shot.set_shooter_view(is_on)

    def reset_camera(self):
        """Fly the camera to the hit's view, or back round the vehicle without one."""
        if self._is_open:
            self._shot.reset_camera()

    def move_camera(self, dx, dy, dz):
        """Turn the camera by the mouse's move (dx, dy in pixels) and zoom it (dz, wheel)."""
        if self._is_open:
            self._camera.move(dx, dy, dz)

    def set_mouse_over(self, is_over):
        """Tell the hangar whether the mouse is over the scene."""
        if self._is_open:
            self._camera.set_mouse_over(is_over)
