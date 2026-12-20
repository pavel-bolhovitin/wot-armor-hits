"""HangarScene: the 3D hangar while the page is open.

The page's lobby state opens it when it is entered and closes it when it is left: the page's view
closes about 0.5 s later, and the main page would show the scene of the page meanwhile. The
hangar stays as the main page shows it; while the scene is open its camera is free and still
(camera.py) and it shows the vehicle the page asks for (vehicle.py), at first its own one.
Closing it puts the camera and the hangar's own vehicle back. What the page asks for while the
scene is closed (its view after the state was left) changes nothing.
"""
from __future__ import absolute_import, division, print_function

from ...game.error_boundary import error_boundary
from .camera import HangarCamera
from .vehicle import HangarVehicle


class HangarScene(object):
    """The hangar's camera and vehicle, the page's while the scene is open."""

    def __init__(self):
        self._camera = HangarCamera()
        self._vehicle = HangarVehicle()
        self._is_open = False

    def open(self):
        """Set the camera free and still."""
        self._is_open = True
        self._camera.free()

    def close(self):
        """Put the camera and the hangar's own vehicle back, each one also when the other one
        fails; the camera first, as it follows the vehicle's changes while it is free."""
        self._is_open = False
        error_boundary('HangarScene: put the camera back', self._camera.restore)()
        error_boundary('HangarScene: show the own vehicle', self._vehicle.show_own)()

    def show_vehicle(self, vehicle_descriptor):
        """Show the vehicle of the compact descriptor (hex); None: no vehicle."""
        if self._is_open:
            self._vehicle.show(vehicle_descriptor)

    def move_camera(self, dx, dy, dz):
        """Turn the camera by the mouse's move (dx, dy in pixels) and zoom it (dz, wheel)."""
        if self._is_open:
            self._camera.move(dx, dy, dz)

    def set_mouse_over(self, is_over):
        """Tell the hangar whether the mouse is over the scene."""
        if self._is_open:
            self._camera.set_mouse_over(is_over)
