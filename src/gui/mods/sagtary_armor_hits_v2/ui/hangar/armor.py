"""HangarArmor: the client's armor overlay on the hangar's vehicle while the page is open.

The overlay is the client's armor page's (Vehicle Hub): its armor inspector component
(ArmorInspectorComponent) on the vehicle's game object, whose system colors the armor. Like the
armor page:

- the overlay types are the page's modes (services.interfaces.Overlay): no overlay, the nominal
  armor, the penetration chance;
- the component is put on when the hangar has loaded a vehicle (onVehicleChanged, the vehicle
  entity's isVehicleLoaded) and taken off when the hangar starts to change it
  (onVehicleChangeStarted); after a change of the type the new one is put on _SHOW_DELAY seconds
  after the old one is taken off: the component system takes the removal in its next update, and
  the game object has the component until then;
- the penetration chance is of a shot of a gun, set as the page sets its attacker's
  (setShellParamsFromVehicle). The shot of a hit: the first one of the attacker's gun with the
  hit's shell kind and premium or not (either when not known). Without a shot the overlay is the
  nominal armor.

The hangar space takes the overlay with it when it is destroyed.
"""
from __future__ import absolute_import, division, print_function

import BigWorld
from cgf_components.armor_inspector_component import ArmorInspectorComponent
from gui.impl.lobby.vehicle_hub.sub_presenters.armor.penetration_utils import (
    setShellParamsFromVehicle)
from helpers import dependency
from items import vehicles
from skeletons.gui.shared.utils import IHangarSpace

from ...game.error_boundary import error_boundary
from ...services.interfaces import Overlay

# Seconds from taking an overlay off to putting another one on.
_SHOW_DELAY = 0.1


def _shot(vehicle_descriptor, shell_kind, is_gold):
    # The first shot of the vehicle's gun with the shell kind (a name of SHELL_TYPES_LIST) and
    # premium or not (either when None); None when the vehicle or the kind is not known or the gun
    # has none.
    if vehicle_descriptor is None or shell_kind is None:
        return None
    gun = vehicles.VehicleDescr(compactDescr=vehicle_descriptor.decode('hex')).gun
    for shot in gun.shots:
        if shot.shell.kind == shell_kind and is_gold in (None, bool(shot.shell.isGold)):
            return shot
    return None


class HangarArmor(object):
    """The armor overlay on the hangar's vehicle from turn_on() to turn_off(): no overlay at
    first."""

    def __init__(self):
        self._overlay = Overlay.NO_ARMOR
        # The shot of the penetration chance and what it was found by.
        self._shot = None
        self._shot_key = (None, None, None)
        # The client's parameters of the shot's shell (penetration_utils.ShellParams), None
        # without a shot.
        self.shell_params = None
        # The game object the component is on.
        self._game_object = None
        self._callback_id = None
        self._on_change_started = error_boundary('HangarArmor: take the overlay off',
                                                 self._take_off)
        self._on_changed = error_boundary('HangarArmor: put the overlay on', self._put_on)
        self._on_space_destroy = error_boundary('HangarArmor: forget the overlay', self._forget)
        self._on_delay = error_boundary('HangarArmor: put the overlay on', self._put_on_later)

    @property
    def shown_overlay(self):
        """The overlay type the vehicle shows: the penetration chance without a shot is the
        nominal armor."""
        if self._overlay == Overlay.PENETRATION and self._shot is None:
            return Overlay.NOMINAL
        return self._overlay

    def turn_on(self):
        """Follow the hangar's vehicle."""
        hangar_space = dependency.instance(IHangarSpace)
        hangar_space.onVehicleChangeStarted += self._on_change_started
        hangar_space.onVehicleChanged += self._on_changed
        hangar_space.onSpaceDestroy += self._on_space_destroy

    def turn_off(self):
        """Take the overlay off; no overlay and no shot again."""
        hangar_space = dependency.instance(IHangarSpace)
        hangar_space.onSpaceDestroy -= self._on_space_destroy
        hangar_space.onVehicleChanged -= self._on_changed
        hangar_space.onVehicleChangeStarted -= self._on_change_started
        self._take_off()
        self._overlay = Overlay.NO_ARMOR
        self._shot = None
        self._shot_key = (None, None, None)
        self.shell_params = None

    def show(self, overlay):
        """Show the overlay type (one of Overlay.ALL)."""
        if overlay not in Overlay.ALL:
            raise ValueError('not an overlay type: %r' % overlay)
        if overlay != self._overlay:
            self._overlay = overlay
            self._show_again()

    def set_shot(self, vehicle_descriptor, shell_kind, is_gold):
        """Set the shot of the penetration chance, the one of a hit: the attacker's vehicle
        (compact descriptor, hex), the shell kind (a name of SHELL_TYPES_LIST), premium or not;
        each one None when not known."""
        key = (vehicle_descriptor, shell_kind, is_gold)
        if key == self._shot_key:
            return
        had_shot = self._shot is not None
        self._shot_key = key
        self._shot = _shot(vehicle_descriptor, shell_kind, is_gold)
        self._set_shell()
        if self._overlay == Overlay.PENETRATION and (self._shot is not None) != had_shot:
            self._show_again()

    def _set_shell(self):
        hangar_space = dependency.instance(IHangarSpace)
        self.shell_params = None
        if self._shot is not None and hangar_space.spaceID is not None:
            self.shell_params = setShellParamsFromVehicle(self._shot, hangar_space.spaceID)

    def _show_again(self):
        # Another overlay on the vehicle: the old one off, the new one later.
        had_overlay = self._game_object is not None
        self._take_off()
        if had_overlay:
            self._callback_id = BigWorld.callback(_SHOW_DELAY, self._on_delay)
        else:
            self._put_on()

    def _put_on_later(self):
        self._callback_id = None
        self._put_on()

    def _put_on(self, *args):
        if self._overlay == Overlay.NO_ARMOR or self._game_object is not None:
            return
        hangar_space = dependency.instance(IHangarSpace)
        entity = hangar_space.getVehicleEntity() if hangar_space.isModelLoaded else None
        if entity is None or not entity.isVehicleLoaded:
            return
        game_object = entity.appearance.gameObject
        if not game_object.hasComponent(ArmorInspectorComponent):
            component = ArmorInspectorComponent()
            component.showProbability = self.shown_overlay == Overlay.PENETRATION
            game_object.assignComponent(component)
        self._game_object = game_object

    def _take_off(self, *args):
        self._cancel_delay()
        game_object, self._game_object = self._game_object, None
        if game_object is not None and game_object.findWrite(ArmorInspectorComponent) is not None:
            game_object.removeComponent(ArmorInspectorComponent)

    def _forget(self, *args):
        self._cancel_delay()
        self._game_object = None

    def _cancel_delay(self):
        if self._callback_id is not None:
            BigWorld.cancelCallback(self._callback_id)
            self._callback_id = None
