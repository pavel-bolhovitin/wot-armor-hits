# -*- coding: utf-8 -*-
"""readVehicleState: a vehicle as the client has it now (store/vehicle_state.py), its values as they are."""
import Math
from vehicle_systems.tankStructure import TankPartNames

from gui.mods.sagtary_armor_hits.collect.plain import plain
from gui.mods.sagtary_armor_hits.store.vehicle_state import partMatrices, vehicleState


def _read(read):
    # What read() gives, as plain values; None when the client cannot tell it.
    try:
        return plain(read())
    except Exception:
        return None


def _partMatrix(vehicle, part):
    # The world matrix of the node the client puts the hit effects of the vehicle's part on.
    nodeName = TankPartNames.getActualNodeNameByPartName(part)
    return Math.Matrix(vehicle.appearance.compoundModel.node(nodeName))


def readVehicleState(vehicle):
    # The vehicle's state (store/vehicle_state.vehicleState); None for a vehicle the client does not see.
    if vehicle is None:
        return None
    if getattr(vehicle, 'appearance', None) is None:
        aimParams, matrices = None, None
    else:
        aimParams = _read(vehicle.getAimParams)
        matrices = partMatrices(
            chassis=_read(lambda: _partMatrix(vehicle, TankPartNames.CHASSIS)),
            hull=_read(lambda: _partMatrix(vehicle, TankPartNames.HULL)),
            turret=_read(lambda: _partMatrix(vehicle, TankPartNames.TURRET)),
            gun=_read(lambda: _partMatrix(vehicle, TankPartNames.GUN)),
        )
    return vehicleState(
        id=vehicle.id,
        isAlive=_read(vehicle.isAlive),
        health=_read(lambda: vehicle.health),
        position=_read(lambda: vehicle.position),
        matrix=_read(lambda: Math.Matrix(vehicle.matrix)),
        aimParams=aimParams,
        partMatrices=matrices,
    )
