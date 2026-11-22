# -*- coding: utf-8 -*-
"""Tracers: each call of PlayerAvatar.showTracer, stopTracer and explodeProjectile, of every shell the client sees, with
its arguments by the client's names (client 2.4.1, the types of entity_defs) and the client's clock of the server at the
call. "event" tells the kind of a tracer record; shotID links the records of one shell.

Each function makes one record from all its fields, in the file's order: a field missing or unknown is a TypeError."""
from collections import OrderedDict


def showTracer(serverTime, shooterID, shotID, isRicochet, effectsIndex, prefabEffIndex, shellTypeIdx, shellCaliber,
               refStartPoint, velocity, gravity, maxShotDist, gunIndex, gunInstallationIndex):
    # A call of PlayerAvatar.showTracer: a shell's tracer starts.
    return OrderedDict((
        ('event', 'showTracer'),
        ('serverTime', serverTime),
        # PlayerAvatar.showTracer:
        ('shooterID', shooterID),           # OBJECT_ID
        ('shotID', shotID),                 # SHOT_ID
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


def stopTracer(serverTime, shotID, endPoint):
    # A call of PlayerAvatar.stopTracer: a shell's tracer stops.
    return OrderedDict((
        ('event', 'stopTracer'),
        ('serverTime', serverTime),
        # PlayerAvatar.stopTracer:
        ('shotID', shotID),                 # SHOT_ID
        ('endPoint', endPoint),             # VECTOR3: where the tracer stopped, in the world
    ))


def explodeProjectile(serverTime, shotID, effectsIndex, prefabEffIndex, effectMaterialIndex, shellTypeIdx,
                      shellCaliber, endPoint, velocityDir, speed, damagedDestructibles):
    # A call of PlayerAvatar.explodeProjectile: a shell exploded.
    return OrderedDict((
        ('event', 'explodeProjectile'),
        ('serverTime', serverTime),
        # PlayerAvatar.explodeProjectile:
        ('shotID', shotID),                 # SHOT_ID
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
