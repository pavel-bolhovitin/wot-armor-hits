# -*- coding: utf-8 -*-
"""Hits: each call of Vehicle.showDamageFromShot and showDamageFromExplosion, on every vehicle the client sees, with
its arguments by the client's names (client 2.4.1, the types of entity_defs), the client's clock of the server at the
call and what the collector read of the client then. "kind" tells the kind of a hit: "shot" (showDamageFromShot) or
"explosion" (showDamageFromExplosion)."""
from gui.mods.sagtary_armor_hits.store.record import record

SHOT_FIELDS = (
    ('kind', 'shot'),
    ('serverTime', 0.0),
    ('vehicleID', 0),           # the vehicle hit: the entity the method is called on
    # Vehicle.showDamageFromShot:
    ('attackerID', 0),          # OBJECT_ID
    ('hitPoints', ()),          # ARRAY<VEHICLE_HIT_POINT>: [{HIT_POINT_FIELDS}]
    ('effectsIndex', 0),        # UINT8
    ('prefabEffIndex', 0),      # UINT8
    ('damage', 0),              # INT32
    ('damageFactor', 0),        # UINT8
    ('lastMaterialIsShield', False),
                                # BOOL
    ('shellVelocity', 0.0),     # FLOAT32
    ('gunInstallationIndex', 0),
                                # UINT8
    # Read at the call:
    ('decodedHitPoints', None), # each hit point by DamageFromShotDecoder.parseHitPoint: [{DECODED_HIT_POINT_FIELDS} or
                                # None for one it cannot decode]; None without the vehicle's collision model
    ('vehicle', None),          # {vehicle_state.VEHICLE_STATE_FIELDS} of the vehicle hit
    ('attacker', None),         # {vehicle_state.VEHICLE_STATE_FIELDS} of the attacker; None when the client does not
                                # see it
)

EXPLOSION_FIELDS = (
    ('kind', 'explosion'),
    ('serverTime', 0.0),
    ('vehicleID', 0),           # the vehicle hit: the entity the method is called on
    # Vehicle.showDamageFromExplosion:
    ('attackerID', 0),          # OBJECT_ID
    ('center', ()),             # VECTOR3: where the shell burst, in the world
    ('effectsIndex', 0),        # UINT8
    ('damage', 0),              # INT32
    ('damageFactor', 0),        # UINT8
    ('gunInstallationIndex', 0),
                                # UINT8
    # Read at the call:
    ('vehicle', None),          # {vehicle_state.VEHICLE_STATE_FIELDS} of the vehicle hit
    ('attacker', None),         # {vehicle_state.VEHICLE_STATE_FIELDS} of the attacker; None when the client does not
                                # see it
)

HIT_POINT_FIELDS = (            # VEHICLE_HIT_POINT: a hit point as the server packs it
    ('networkID', 0),           # the game object of a dynamic part (a wheel), 0 for none
    ('segment', 0),             # the part and the shell's way through its armor, packed
    ('params', 0),              # the hit type, the shell type and the caliber, packed
)

DECODED_HIT_POINT_FIELDS = (    # DamageFromShotDecoder.parseHitPoint
    ('compIdx', 0),             # the part: chassis 0, hull 1, turret 2, gun 3; below 0 a dynamic part
    ('hitEffectCode', 0),       # constants.VEHICLE_HIT_EFFECT
    ('start', ()),              # the shell's way before the armor, in the part's space
    ('end', ()),                # the shell's way behind the armor
    ('hitType', 0),             # constants.VEHICLE_HIT_EFFECT
    ('shellType', 0),           # index in constants.SHELL_TYPES_LIST
    ('caliber', 0.0),           # millimetres
)


def shotHit(**values):
    return record(SHOT_FIELDS, values)


def explosionHit(**values):
    return record(EXPLOSION_FIELDS, values)


def hitPoint(**values):
    return record(HIT_POINT_FIELDS, values)


def decodedHitPoint(**values):
    return record(DECODED_HIT_POINT_FIELDS, values)
