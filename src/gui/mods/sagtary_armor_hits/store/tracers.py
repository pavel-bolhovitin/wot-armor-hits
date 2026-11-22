# -*- coding: utf-8 -*-
"""Tracers: each call of PlayerAvatar.showTracer, stopTracer and explodeProjectile, of every shell the client sees, with
its arguments by the client's names (client 2.4.1, the types of entity_defs) and the client's clock of the server at the
call. "event" tells the kind of a tracer record; shotID links the records of one shell."""
from gui.mods.sagtary_armor_hits.store.record import record

SHOW_TRACER_FIELDS = (
    ('event', 'showTracer'),
    ('serverTime', 0.0),
    # PlayerAvatar.showTracer:
    ('shooterID', 0),           # OBJECT_ID
    ('shotID', 0),              # SHOT_ID
    ('isRicochet', False),      # BOOL: the shell going on after a ricochet
    ('effectsIndex', 0),        # UINT8
    ('prefabEffIndex', 0),      # UINT8
    ('shellTypeIdx', 0),        # UINT8: index in constants.SHELL_TYPES_LIST
    ('shellCaliber', 0.0),      # FLOAT32
    ('refStartPoint', ()),      # VECTOR3: where the shell starts, in the world
    ('velocity', ()),           # VECTOR3: its velocity there
    ('gravity', 0.0),           # FLOAT32
    ('maxShotDist', 0.0),       # FLOAT32
    ('gunIndex', 0),            # UINT8
    ('gunInstallationIndex', 0),
                                # UINT8
)

STOP_TRACER_FIELDS = (
    ('event', 'stopTracer'),
    ('serverTime', 0.0),
    # PlayerAvatar.stopTracer:
    ('shotID', 0),              # SHOT_ID
    ('endPoint', ()),           # VECTOR3: where the tracer stopped, in the world
)

EXPLODE_PROJECTILE_FIELDS = (
    ('event', 'explodeProjectile'),
    ('serverTime', 0.0),
    # PlayerAvatar.explodeProjectile:
    ('shotID', 0),              # SHOT_ID
    ('effectsIndex', 0),        # UINT8
    ('prefabEffIndex', 0),      # UINT8
    ('effectMaterialIndex', 0), # UINT8
    ('shellTypeIdx', 0),        # UINT8: index in constants.SHELL_TYPES_LIST
    ('shellCaliber', 0.0),      # FLOAT32
    ('endPoint', ()),           # VECTOR3: where the shell exploded, in the world
    ('velocityDir', ()),        # VECTOR3
    ('speed', 0.0),             # FLOAT32
    ('damagedDestructibles', ()),
                                # ARRAY<UINT32>
)


def showTracer(**values):
    return record(SHOW_TRACER_FIELDS, values)


def stopTracer(**values):
    return record(STOP_TRACER_FIELDS, values)


def explodeProjectile(**values):
    return record(EXPLODE_PROJECTILE_FIELDS, values)
