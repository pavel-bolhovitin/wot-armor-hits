"""HangarArmorTooltip: the armor under the mouse on the hangar's vehicle while the page is open.

The tooltip is the client's armor page's (ArmorTooltipWindow): the armor layers, their nominal
and resulting armor, the angle, the penetration chance. Like the armor page (ArmorSubPresenter),
it follows the mouse events of the game (gui.g_mouseEventHandlers) while the client has the mouse
over the vehicle (HangarSpace.onMouseEnter, onMouseExit; the vehicle is selectable while the page
is open) and over the 3D scene (isCursorOver3DScene, told by the page): each event moves the
window to the mouse and fills it with the armor on the mouse's ray. Without mouse events nothing
is done. The overlay type and the shell are the armor overlay's (armor.py). While there is a
window, the client's armor cursor is on.

The window must be quick to come. Version 1 found in the game (docs/architecture.md):

- the window's page tells the client its size only from its first drawing, and draws nothing
  without armor layers. A window loaded empty, or filled after load(), comes only when the client
  gives up waiting for the size, 3 s later ("Size calculation timeout"). So a window is made only
  where the ray meets armor (a collision with a material) and is filled before load(); it goes
  where the ray meets none;
- a window made beforehand and kept hidden is no way: the client has one tooltip window at a time,
  and another tooltip destroys it (then onStatusChanged tells it, and the window is forgotten);
- the page tells the mouse left the scene for a frame now and then: the window goes only after
  _AWAY seconds away from it.

An error stops the tooltip until the page is opened again: not one in game.log for each mouse
event.
"""
from __future__ import absolute_import, division, print_function

import BigWorld
import GUI
from frameworks.wulf import WindowStatus
from gui import g_mouseEventHandlers
from gui.impl.lobby.vehicle_hub.sub_presenters.armor.armor_tooltip import ArmorTooltipWindow
from gui.impl.lobby.vehicle_hub.sub_presenters.armor.utils import (getCollisionsAtCursor,
                                                                   getCursorPositionInPixels)
from helpers import dependency
from skeletons.account_helpers.settings_core import ISettingsCore
from skeletons.gui.shared.utils import IHangarSpace

from ...game.error_boundary import error_boundary

# Seconds the mouse is away from the scene before the window goes.
_AWAY = 0.15


class HangarArmorTooltip(object):
    """The armor tooltip at the mouse from turn_on() to turn_off(); armor: armor.HangarArmor."""

    def __init__(self, armor):
        self._armor = armor
        self._is_on = False
        # The client has the mouse over the hangar's vehicle.
        self._is_mouse_over = False
        # The client's window and the vehicle entity it was made for; None without it.
        self._window = None
        self._entity = None
        # Takes the window off when the mouse has been away from the scene for _AWAY seconds.
        self._away_id = None
        self._guarded_update = error_boundary('HangarArmorTooltip: show the armor', self._update)
        self._guarded_take_off = error_boundary('HangarArmorTooltip: take the window off',
                                                self._take_off)
        self._on_away = error_boundary('HangarArmorTooltip: the mouse is away', self._away)
        self._on_mouse_enter = error_boundary('HangarArmorTooltip: the mouse over the vehicle',
                                              self._mouse_enter)
        self._on_mouse_exit = error_boundary('HangarArmorTooltip: the mouse off the vehicle',
                                             self._mouse_exit)
        self._on_status_changed = error_boundary('HangarArmorTooltip: forget the window',
                                                 self._status_changed)

    def turn_on(self):
        """Follow the mouse over the hangar's vehicle."""
        hangar_space = dependency.instance(IHangarSpace)
        self._is_on = True
        # The mouse may be over the vehicle already: the client does not tell it again.
        target = BigWorld.target()
        self._is_mouse_over = target is not None and target == hangar_space.getVehicleEntity()
        g_mouseEventHandlers.add(self._follow)
        hangar_space.onNotifyCursorOver3dScene += self._follow
        hangar_space.onVehicleChangeStarted += self._guarded_take_off
        hangar_space.onMouseEnter += self._on_mouse_enter
        hangar_space.onMouseExit += self._on_mouse_exit
        if hangar_space.space is not None:
            hangar_space.lockVehicleSelectable(self)

    def turn_off(self):
        """Take the window off and stop following."""
        hangar_space = dependency.instance(IHangarSpace)
        self._is_on = False
        g_mouseEventHandlers.discard(self._follow)
        hangar_space.onMouseExit -= self._on_mouse_exit
        hangar_space.onMouseEnter -= self._on_mouse_enter
        hangar_space.onVehicleChangeStarted -= self._guarded_take_off
        hangar_space.onNotifyCursorOver3dScene -= self._follow
        if hangar_space.space is not None:
            hangar_space.unlockVehicleSelectable(self)
        self._take_off()

    def _follow(self, *args):
        # A mouse event (the other handlers get it too: nothing returned), or the mouse came over
        # the scene or left it. An error in the update leaves the tooltip off.
        if not self._is_on:
            return
        self._is_on = False
        self._guarded_update()
        if not self._is_on:
            self._guarded_take_off()

    def _update(self):
        if self._is_over_scene():
            self._cancel_away()
            self._show()
        elif self._window is not None and self._away_id is None:
            self._away_id = BigWorld.callback(_AWAY, self._on_away)
        self._is_on = True

    @staticmethod
    def _is_over_scene():
        cursor = GUI.mcursor()
        return (cursor.inWindow and cursor.inFocus
                and dependency.instance(IHangarSpace).isCursorOver3DScene)

    def _show(self):
        # The window with the armor on the mouse's ray; none where there is no armor.
        hangar_space = dependency.instance(IHangarSpace)
        entity = None
        if self._is_mouse_over and hangar_space.isModelLoaded:
            entity = hangar_space.getVehicleEntity()
        collisions = [] if entity is None else getCollisionsAtCursor(entity)
        if all(collision.matInfo is None for collision in collisions):
            self._take_off()
            return
        if self._window is not None and self._entity is not entity:
            self._take_off()
        if self._window is None:
            self._window = ArmorTooltipWindow(entity)
            self._entity = entity
            self._window.onStatusChanged += self._on_status_changed
            # Filled before load(), never after: see the module's text.
            self._fill(collisions)
            self._window.load()
            GUI.switchArmorInspectorCursor(True)
        else:
            self._fill(collisions)

    def _fill(self, collisions):
        # The window at the mouse, in pixels of the interface, with the armor.
        scale = dependency.instance(ISettingsCore).interfaceScale.get()
        x, y = (int(pixels // scale) for pixels in getCursorPositionInPixels())
        self._window.move(x, y)
        self._window.update(self._armor.shown_overlay, self._armor.shell_params, collisions)

    def _mouse_enter(self, entity):
        if entity == dependency.instance(IHangarSpace).getVehicleEntity():
            self._is_mouse_over = True
            self._follow()

    def _mouse_exit(self, entity):
        if entity == dependency.instance(IHangarSpace).getVehicleEntity():
            self._is_mouse_over = False
            self._take_off()

    def _away(self):
        self._away_id = None
        if self._is_over_scene():
            self._follow()
        else:
            self._take_off()

    def _status_changed(self, status):
        # The client destroyed the window: another tooltip came.
        if status == WindowStatus.DESTROYED:
            self._forget()

    def _take_off(self, *args):
        window = self._window
        if window is not None:
            self._forget()
            window.destroy()
        self._cancel_away()

    def _forget(self):
        self._cancel_away()
        window, self._window, self._entity = self._window, None, None
        window.onStatusChanged -= self._on_status_changed
        GUI.switchArmorInspectorCursor(False)

    def _cancel_away(self):
        if self._away_id is not None:
            BigWorld.cancelCallback(self._away_id)
            self._away_id = None
