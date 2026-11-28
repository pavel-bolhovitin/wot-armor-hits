# -*- coding: utf-8 -*-
"""Hits: each call of Vehicle.showDamageFromShot and showDamageFromExplosion, on every vehicle the client sees, with
its arguments by the client's names (client 2.4.1, the types of entity_defs), the two players' by the mod's
(targetPlayerId, attackerPlayerId: players.py's battlePlayerId), the client's clock of the server at the call and what
the collector read of the client then. "kind" tells the kind of a hit: "shot" (showDamageFromShot) or
"explosion" (showDamageFromExplosion).

Each function makes one record from all its fields, in the file's order: a field missing or unknown is a TypeError."""
from collections import OrderedDict


def shotHit(serverTime, targetPlayerId, attackerPlayerId, hitPoints, effectsIndex, prefabEffIndex, damage,
            damageFactor, lastMaterialIsShield, shellVelocity, gunInstallationIndex, decodedHitPoints, vehicle,
            attacker):
    # A call of Vehicle.showDamageFromShot: a shell hit a vehicle.
    return OrderedDict((
        ('kind', 'shot'),
        ('serverTime', serverTime),
        ('targetPlayerId', targetPlayerId), # the player hit: the arena vehicleID of the entity the method is called on
        # Vehicle.showDamageFromShot:
        ('attackerPlayerId', attackerPlayerId),
                                            # attackerID, OBJECT_ID: the attacker's arena vehicleID
        ('hitPoints', hitPoints),           # ARRAY<VEHICLE_HIT_POINT>: [hitPoint]
        ('effectsIndex', effectsIndex),     # UINT8
        ('prefabEffIndex', prefabEffIndex), # UINT8
        ('damage', damage),                 # INT32
        ('damageFactor', damageFactor),     # UINT8
        ('lastMaterialIsShield', lastMaterialIsShield),
                                            # BOOL
        ('shellVelocity', shellVelocity),   # FLOAT32
        ('gunInstallationIndex', gunInstallationIndex),
                                            # UINT8
        # Read at the call:
        ('decodedHitPoints', decodedHitPoints),
                                            # each hit point by DamageFromShotDecoder.parseHitPoint: [decodedHitPoint
                                            # or None for one it cannot decode]; None without the vehicle's collision
                                            # model
        ('vehicle', vehicle),               # vehicle_state.vehicleState of the vehicle hit
        ('attacker', attacker),             # vehicle_state.vehicleState of the attacker; None when the client does
                                            # not see it
    ))


def explosionHit(serverTime, targetPlayerId, attackerPlayerId, center, effectsIndex, damage, damageFactor,
                 gunInstallationIndex, vehicle, attacker):
    # A call of Vehicle.showDamageFromExplosion: a high explosive shell burst near a vehicle or on it.
    return OrderedDict((
        ('kind', 'explosion'),
        ('serverTime', serverTime),
        ('targetPlayerId', targetPlayerId), # the player hit: the arena vehicleID of the entity the method is called on
        # Vehicle.showDamageFromExplosion:
        ('attackerPlayerId', attackerPlayerId),
                                            # attackerID, OBJECT_ID: the attacker's arena vehicleID
        ('center', center),                 # VECTOR3: where the shell burst, in the world
        ('effectsIndex', effectsIndex),     # UINT8
        ('damage', damage),                 # INT32
        ('damageFactor', damageFactor),     # UINT8
        ('gunInstallationIndex', gunInstallationIndex),
                                            # UINT8
        # Read at the call:
        ('vehicle', vehicle),               # vehicle_state.vehicleState of the vehicle hit
        ('attacker', attacker),             # vehicle_state.vehicleState of the attacker; None when the client does
                                            # not see it
    ))


def hitPoint(networkID, segment, params):
    # VEHICLE_HIT_POINT: a hit point as the server packs it.
    return OrderedDict((
        ('networkID', networkID),           # the game object of a dynamic part (a wheel), 0 for none
        ('segment', segment),               # the part and the shell's way through its armor, packed
        ('params', params),                 # the hit type, the shell type and the caliber, packed
    ))


def decodedHitPoint(compIdx, hitEffectCode, start, end, hitType, shellType, caliber):
    # A hit point as DamageFromShotDecoder.parseHitPoint decodes it.
    return OrderedDict((
        ('compIdx', compIdx),               # the part: chassis 0, hull 1, turret 2, gun 3; below 0 a dynamic part
        ('hitEffectCode', hitEffectCode),   # constants.VEHICLE_HIT_EFFECT
        ('start', start),                   # the shell's way before the armor, in the part's space
        ('end', end),                       # the shell's way behind the armor
        ('hitType', hitType),               # constants.VEHICLE_HIT_EFFECT
        ('shellType', shellType),           # index in constants.SHELL_TYPES_LIST
        ('caliber', caliber),               # millimetres
    ))
