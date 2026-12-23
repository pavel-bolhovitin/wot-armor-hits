"""The client's vehicles and shells (items.vehicles) of a battle: for the queries
(ClientVehicleItems), the vehicle and the shot of a hit for the page.

The battles are of this client, so it has every vehicle and shell they name: a missing one is an
error.
"""
from __future__ import absolute_import, division, print_function

from items import ITEM_TYPES, parseIntCompactDescr, vehicles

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
    """services.interfaces.VehicleItems on the client's items; the shells of each vehicle are
    read once."""

    def __init__(self):
        # {vehicle descriptor: its gun's shells}.
        self._gun_shells = {}

    def gun_shells(self, vehicle_descriptor):
        if vehicle_descriptor not in self._gun_shells:
            self._gun_shells[vehicle_descriptor] = tuple(
                _shell(shot.shell) for shot in vehicle(vehicle_descriptor).gun.shots)
        return self._gun_shells[vehicle_descriptor]

    def shell(self, compact_descr):
        if parseIntCompactDescr(compact_descr)[0] != ITEM_TYPES.shell:
            return None
        return _shell(vehicles.getItemByCompactDescr(compact_descr))

    def extra_name(self, vehicle_descriptor, extra_index):
        return vehicle(vehicle_descriptor).extras[extra_index].name
