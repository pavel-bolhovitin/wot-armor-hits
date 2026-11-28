# -*- coding: utf-8 -*-
"""Vehicles: the vehicles of the players of a battle (players.py), each from when the recorder's client knew it: a
player's vehicle is the pair of the player and the vehicle's type (.claude/rules/battle-modes.md). A player has one
more when its vehicle type changes (a respawn on another vehicle, a vehicle the fog of war hid until then); a vehicle
the client does not know is not here. The vehicle of a hit's player: the player's last vehicle with serverTime <= the
hit's serverTime.

Each function makes one record from all its fields, in the file's order: a field missing or unknown is a TypeError."""
from collections import OrderedDict


def vehicle(playerId, serverTime, vehicleDescriptor):
    # A vehicle of a player, as the client knew it first.
    return OrderedDict((
        ('playerId', playerId),                     # the player: players.player's battlePlayerId
        ('serverTime', serverTime),                 # when the client knew it, BigWorld.serverTime
        ('vehicleDescriptor', vehicleDescriptor),   # VehicleDescr.makeCompactDescr(), hex: the type, the modules; the
                                                    # recorder's one also its optional devices
    ))
