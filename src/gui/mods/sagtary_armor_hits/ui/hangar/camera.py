"""HangarCamera: the hangar's camera while the page is open, free and still.

The camera is the main page's one: the client's hangar camera system (HangarCameraSystem, one a
hangar space, the client's camera manager). The page passes it the mouse over the scene like the
client's SpaceInteractionPresenter: drags and wheel steps (move) as
CameraRelatedEvents.LOBBY_VIEW_MOUSE_MOVE, the mouse over the scene (set_mouse_over) as
NOTIFY_CURSOR_OVER_3DSCENE.

- Free: the hits come from below too, but the hangar camera stops at the floor (its collisions)
  and does not look from under the vehicle (its pitch limits, about -80 to -4 degrees). While the
  page is open the collisions are off and the pitch limits are _FREE_PITCH; then they are put
  back, and the camera into them. The pitch limits are in the camera system's private mouse
  params: the client has no API for them.
- Still: the client's idle flight round the vehicle (after a while without the mouse) and its
  parallax (the camera follows the cursor a little) are off, as the client turns them off for
  its ammunition setup (FORCE_DISABLE_IDLE_PARALAX_MOVEMENT; the client counts the turnings off).

The camera system sets all that again when it sets a camera up (onCameraSwitched), and version
1 found the pitch limits set again when the vehicle changes (onVehicleChanged): so it is set again
then. The camera system's own camera (one a hangar space) is the engine's current one while the
system does not fly between two cameras (isCameraSwitching).

The chosen hit's view (fly_to): the camera flies in _FLIGHT seconds round a point, the hit's,
from a direction (HangarCameraSystem.moveCamera); the mouse then turns it round that point.
fly_back flies it back round the vehicle, as the hangar has it (resetCameraTarget); restore puts
it back at once.
"""
from __future__ import absolute_import, division, print_function

import BigWorld
import CGF
import Math
from cgf_components.hangar_camera_manager import HangarCameraSystem
from gui.hangar_cameras.hangar_camera_common import CameraRelatedEvents
from gui.shared import EVENT_BUS_SCOPE, events, g_eventBus
from helpers import dependency
from skeletons.gui.shared.utils import IHangarSpace

from ...game.error_boundary import error_boundary

# Radians of the camera's pitch limits both ways while the page is open: almost straight up and
# down.
_FREE_PITCH = (-1.5, 1.5)
# The camera system's mouse params (_MouseMoveParams), private.
_MOUSE_PARAMS = '_HangarCameraSystem__mouseMoveParams'
# Seconds of the camera's flight to a view.
_FLIGHT = 0.5


def _turn_idle_off(is_off):
    # The client's idle flight and parallax off or on again.
    g_eventBus.handleEvent(CameraRelatedEvents(
        CameraRelatedEvents.FORCE_DISABLE_IDLE_PARALAX_MOVEMENT,
        ctx={'isDisable': is_off, 'setIdle': True, 'setParallax': True}), EVENT_BUS_SCOPE.LOBBY)


class HangarCamera(object):
    """The hangar camera, free and still from free() to restore()."""

    def __init__(self):
        # The client's camera system while the camera is free and the hangar space lives.
        self._system = None
        # The hangar's pitch limits (Math.Vector2), to put back.
        self._pitch = None
        # The camera system's own camera, its collisions off.
        self._camera = None
        # The camera flew round another point than the vehicle (fly_to).
        self._is_moved = False
        self._on_changed = error_boundary('HangarCamera: set the camera again', self._set_again)
        self._on_space_destroy = error_boundary('HangarCamera: forget the camera', self._forget)

    def free(self):
        """Set the camera free and still."""
        hangar_space = dependency.instance(IHangarSpace)
        hangar_space.onVehicleChanged += self._on_changed
        hangar_space.onSpaceDestroy += self._on_space_destroy
        _turn_idle_off(True)
        if hangar_space.spaceID is None:
            return
        self._system = CGF.getSystem(hangar_space.spaceID, HangarCameraSystem)
        self._system.onCameraSwitched += self._on_changed
        self._set_free()

    def restore(self):
        """Put the camera back as the hangar has it, into its pitch limits."""
        hangar_space = dependency.instance(IHangarSpace)
        hangar_space.onSpaceDestroy -= self._on_space_destroy
        hangar_space.onVehicleChanged -= self._on_changed
        _turn_idle_off(False)
        system, camera, is_moved = self._system, self._camera, self._is_moved
        self._forget()
        if system is not None:
            if is_moved:
                system.resetCameraTarget(duration=0)
            self._mouse_params(system).pitchConstraints = self._pitch
            if not system.isCameraSwitching():
                # moveCamera keeps the pitch within the limits.
                system.moveCamera(pitch=Math.Matrix(BigWorld.camera().source).pitch)
        if camera is not None:
            _set_collisions(camera, True)

    def fly_to(self, target, yaw, pitch, distance):
        """Fly the camera round the target (Math.Vector3), looking from the yaw and the pitch
        (radians, within the free pitch limits), distance meters away."""
        if self._system is None:
            return
        low, high = _FREE_PITCH
        self._system.moveCamera(targetPos=target, yaw=yaw, pitch=min(max(pitch, low), high),
                                distance=distance, duration=_FLIGHT)
        self._is_moved = True

    def fly_back(self):
        """Fly the camera back round the vehicle, as the hangar has it."""
        if self._system is None or not self._is_moved:
            return
        self._system.resetCameraTarget(duration=_FLIGHT)
        self._is_moved = False

    @staticmethod
    def move(dx, dy, dz):
        """Turn the camera by the mouse's move (dx, dy in pixels) and zoom it (dz, wheel)."""
        g_eventBus.handleEvent(CameraRelatedEvents(
            CameraRelatedEvents.LOBBY_VIEW_MOUSE_MOVE, ctx={'dx': dx, 'dy': dy, 'dz': dz}),
            EVENT_BUS_SCOPE.GLOBAL)

    @staticmethod
    def set_mouse_over(is_over):
        """Tell the hangar whether the mouse is over the scene."""
        g_eventBus.handleEvent(events.LobbySimpleEvent(
            events.LobbySimpleEvent.NOTIFY_CURSOR_OVER_3DSCENE, ctx={'isOver3dScene': is_over}),
            EVENT_BUS_SCOPE.GLOBAL)

    def _set_again(self, *args):
        # The client set the camera up: free and still again. Turning the idle flight on and off
        # keeps the client's count.
        _turn_idle_off(False)
        _turn_idle_off(True)
        if self._system is not None:
            self._set_free()

    def _set_free(self):
        # The pitch limits the client set (not the free ones) are the hangar's.
        params = self._mouse_params(self._system)
        pitch = params.pitchConstraints
        if (pitch[0], pitch[1]) != _FREE_PITCH:
            self._pitch = Math.Vector2(pitch)
        params.pitchConstraints = Math.Vector2(*_FREE_PITCH)
        if not self._system.isCameraSwitching():
            self._camera = BigWorld.camera()
            _set_collisions(self._camera, False)

    def _forget(self, *args):
        # The camera system and its camera go with the hangar space.
        system, self._system, self._camera = self._system, None, None
        self._is_moved = False
        if system is not None:
            system.onCameraSwitched -= self._on_changed

    @staticmethod
    def _mouse_params(system):
        return getattr(system, _MOUSE_PARAMS)


def _set_collisions(camera, is_on):
    camera.setDynamicCollisions(is_on)
    camera.enableCollisions(is_on)
