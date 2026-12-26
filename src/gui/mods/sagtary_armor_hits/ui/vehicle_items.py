"""The client's vehicles and shells (items.vehicles) of a battle: for the queries
(ClientVehicleItems), the vehicle and the shot of a hit for the page.

A battle can be of another version of the game: the page asks has_vehicle first and shows a
vehicle the client does not have as one not known (queries/known_vehicles.py). In the functions
here a missing vehicle is an error.
"""
from __future__ import absolute_import, division, print_function

from items import ITEM_TYPES, parseIntCompactDescr, vehicles

from ..game.error_boundary import error_boundary
from ..services.interfaces import Shell, VehicleItems


def vehicle(vehicle_descriptor):
    """Return the client's vehicle descriptor (items.vehicles.VehicleDescr) of the compact
    descriptor (hex)."""
    return vehicles.VehicleDescr(compactDescr=vehicle_descriptor.decode('hex'))


def hit_shot(vehicle_descriptor, shell_kind, is_gold):
    """Return the client's shot of a hit: the first one of the gun of the attacker's vehicle
    (compact descriptor, hex) with the shell kind (a name of SHELL_TYPES_LIST) and premium or not
    (either when None); None when the vehicle or the kind is not known or the gun has none."""
    if vehicle_descriptor is None or shell_kind is None:
        return None
    for shot in vehicle(vehicle_descriptor).gun.shots:
        if shot.shell.kind == shell_kind and is_gold in (None, bool(shot.shell.isGold)):
            return shot
    return None


def _shell(descriptor):
    return Shell(kind=descriptor.kindIdx, is_gold=bool(descriptor.isGold),
                 caliber=descriptor.caliber)


class ClientVehicleItems(VehicleItems):
    """services.interfaces.VehicleItems on the client's items; each vehicle and its shells
    are read once."""

    def __init__(self):
        # {vehicle descriptor: whether the client has it}.
        self._known = {}
        # {vehicle descriptor: its gun's shells}.
        self._gun_shells = {}

    def has_vehicle(self, vehicle_descriptor):
        if vehicle_descriptor not in self._known:
            # The client raises for a vehicle or a module it does not have.
            found = error_boundary('read the vehicle %s' % vehicle_descriptor, vehicle)(
                vehicle_descriptor)
            self._known[vehicle_descriptor] = found is not None
        return self._known[vehicle_descriptor]

    def gun_shells(self, vehicle_descriptor):
        if vehicle_descriptor not in self._gun_shells:
            self._gun_shells[vehicle_descriptor] = tuple(
                _shell(shot.shell) for shot in vehicle(vehicle_descriptor).gun.shots)
        return self._gun_shells[vehicle_descriptor]

    def shell(self, compact_descr):
        if parseIntCompactDescr(compact_descr)[0] != ITEM_TYPES.shell or (
                not vehicles.isItemWithCompactDescrExist(compact_descr)):
            return None
        return _shell(vehicles.getItemByCompactDescr(compact_descr))

    def extra_name(self, vehicle_descriptor, extra_index):
        return vehicle(vehicle_descriptor).extras[extra_index].name
