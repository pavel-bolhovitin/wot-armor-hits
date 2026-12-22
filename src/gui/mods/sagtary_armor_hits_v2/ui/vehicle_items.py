"""ClientVehicleItems: the client's vehicles and shells (items.vehicles) for the queries.

The battles are of this client, so it has every vehicle and shell they name: a missing one is an
error.
"""
from __future__ import absolute_import, division, print_function

from items import ITEM_TYPES, parseIntCompactDescr, vehicles

from ..services.interfaces import Shell, VehicleItems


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
            descriptor = vehicles.VehicleDescr(compactDescr=vehicle_descriptor.decode('hex'))
            self._gun_shells[vehicle_descriptor] = tuple(
                _shell(shot.shell) for shot in descriptor.gun.shots)
        return self._gun_shells[vehicle_descriptor]

    def shell(self, compact_descr):
        if parseIntCompactDescr(compact_descr)[0] != ITEM_TYPES.shell:
            return None
        return _shell(vehicles.getItemByCompactDescr(compact_descr))
