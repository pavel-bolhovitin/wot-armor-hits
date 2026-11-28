# -*- coding: utf-8 -*-
"""Tracers: one record per shell the client sees (tracer), keyed by the shell's shotID, with each call of
PlayerAvatar.showTracer, stopTracer and explodeProjectile of the shell in its "events", in the order the calls came.
A call keeps its arguments by the client's names (client 2.4.1, the types of entity_defs), the attacker's by the mod's
(attackerPlayerId: players.py's battlePlayerId), and the client's clock of the server at the call; "event" tells its
kind; its shotID is the tracer's.

A shell's events: its showTracer, its end (stopTracer or explodeProjectile; a high explosive shell may have both), then
for each ricochet one more showTracer (isRicochet) and its end. Any of them may not come: the client did not get it.
The calls of one server frame have the same serverTime, so only their order tells which came first.

Each function makes one record from all its fields, in the file's order: a field missing or unknown is a TypeError."""
from collections import OrderedDict


def tracer(shotID):
    # A shell's tracer, without events yet: battle.Battle.addTracerEvent adds them.
    return OrderedDict((
        ('shotID', shotID),                 # SHOT_ID: the shell, the same in all its calls
        ('events', []),                     # showTracer, stopTracer, explodeProjectile: its calls, in the order they came
    ))


def showTracer(serverTime, attackerPlayerId, isRicochet, effectsIndex, prefabEffIndex, shellTypeIdx, shellCaliber,
               refStartPoint, velocity, gravity, maxShotDist, gunIndex, gunInstallationIndex):
    # A call of PlayerAvatar.showTracer: a shell's tracer starts.
    return OrderedDict((
        ('event', 'showTracer'),
        ('serverTime', serverTime),
        # PlayerAvatar.showTracer:
        ('attackerPlayerId', attackerPlayerId),
                                            # shooterID, OBJECT_ID: the attacker's arena vehicleID
        ('isRicochet', isRicochet),         # BOOL: the shell going on after a ricochet
        ('effectsIndex', effectsIndex),     # UINT8
        ('prefabEffIndex', prefabEffIndex), # UINT8
        ('shellTypeIdx', shellTypeIdx),     # UINT8: index in constants.SHELL_TYPES_LIST
        ('shellCaliber', shellCaliber),     # FLOAT32
        ('refStartPoint', refStartPoint),   # VECTOR3: where the shell starts, in the world
        ('velocity', velocity),             # VECTOR3: its velocity there
        ('gravity', gravity),               # FLOAT32
        ('maxShotDist', maxShotDist),       # FLOAT32
        ('gunIndex', gunIndex),             # UINT8
        ('gunInstallationIndex', gunInstallationIndex),
                                            # UINT8
    ))


def stopTracer(serverTime, endPoint):
    # A call of PlayerAvatar.stopTracer: a shell's tracer stops.
    return OrderedDict((
        ('event', 'stopTracer'),
        ('serverTime', serverTime),
        # PlayerAvatar.stopTracer:
        ('endPoint', endPoint),             # VECTOR3: where the tracer stopped, in the world
    ))


def explodeProjectile(serverTime, effectsIndex, prefabEffIndex, effectMaterialIndex, shellTypeIdx, shellCaliber,
                      endPoint, velocityDir, speed, damagedDestructibles):
    # A call of PlayerAvatar.explodeProjectile: a shell exploded.
    return OrderedDict((
        ('event', 'explodeProjectile'),
        ('serverTime', serverTime),
        # PlayerAvatar.explodeProjectile:
        ('effectsIndex', effectsIndex),     # UINT8
        ('prefabEffIndex', prefabEffIndex), # UINT8
        ('effectMaterialIndex', effectMaterialIndex),
                                            # UINT8
        ('shellTypeIdx', shellTypeIdx),     # UINT8: index in constants.SHELL_TYPES_LIST
        ('shellCaliber', shellCaliber),     # FLOAT32
        ('endPoint', endPoint),             # VECTOR3: where the shell exploded, in the world
        ('velocityDir', velocityDir),       # VECTOR3
        ('speed', speed),                   # FLOAT32
        ('damagedDestructibles', damagedDestructibles),
                                            # ARRAY<UINT32>
    ))
