# -*- coding: utf-8 -*-
"""The vehicles of the players of the battle the player is in (store/vehicles.py), met with their players (players.py):
when the battle starts, on a hit of the recorder or on it, when the arena's list of the players changes. A vehicle is
added only when the client knows it and its type is not the one of the player's last vehicle: a respawn on the same
vehicle adds none, a respawn on another one or a vehicle the fog of war hid until then adds one.

The descriptor is taken always from one place, the arena's list first, the vehicle the client sees only when the list
has none (.claude/rules/battle-modes.md): the recorder's has its optional devices, which only the list has. Types are
compared by intCD, never the descriptors as strings.
"""
import logging

import BigWorld
from items.vehicles import getVehicleTypeCompactDescr

from gui.mods.sagtary_armor_hits.store.vehicles import vehicle

_logger = logging.getLogger('sagtary.armor_hits')


def _compactDescr(arena, vehicleID):
    # The compact descriptor of the player's vehicle now (VehicleDescr.makeCompactDescr), bytes; None when the client
    # does not know the vehicle.
    info = (arena.vehicles.get(vehicleID) if arena is not None else None) or {}
    descriptor = info.get('vehicleType') or getattr(BigWorld.entities.get(vehicleID), 'typeDescriptor', None)
    if descriptor is None:
        return None
    try:
        return descriptor.makeCompactDescr()
    except Exception:
        _logger.exception('collect: no compact descriptor of the vehicle of %s', vehicleID)
        return None


def meetVehicle(battle, arena, vehicleID):
    # The vehicle of the player (the arena vehicleID) to the battle, when the client knows it and its type is not the
    # one of the player's last vehicle there.
    compactDescr = _compactDescr(arena, vehicleID)
    if compactDescr is None:
        return
    last = battle.lastVehicle(vehicleID)
    if last is not None:
        lastType = getVehicleTypeCompactDescr(last['vehicleDescriptor'].decode('hex'))
        if lastType == getVehicleTypeCompactDescr(compactDescr):
            return
    battle.addVehicle(vehicle(
        battlePlayerId=vehicleID,
        serverTime=BigWorld.serverTime(),
        vehicleDescriptor=compactDescr.encode('hex'),
    ))
