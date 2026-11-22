# -*- coding: utf-8 -*-
"""The state of a vehicle as the client has it at a call: what a hit keeps of its two vehicles (hits.py)."""
from gui.mods.sagtary_armor_hits.store.record import record

VEHICLE_STATE_FIELDS = (
    ('id', 0),                  # the vehicle's entity id: its arena vehicleID
    ('isAlive', None),          # Vehicle.isAlive()
    ('health', None),           # Vehicle.health
    ('position', None),         # Vehicle.position, in the world
    ('matrix', None),           # Vehicle.matrix, in the world
    ('aimParams', None),        # Vehicle.getAimParams(): turret yaw, gun pitch; None without its model
    ('partMatrices', None),     # {PART_MATRICES_FIELDS}; None without its model
)

PART_MATRICES_FIELDS = (        # the world matrix of each part's node the client puts the hit effects on (its points'
                                # space), compoundModel.node; None when the client has none
    ('chassis', None),
    ('hull', None),
    ('turret', None),
    ('gun', None),
)


def vehicleState(**values):
    return record(VEHICLE_STATE_FIELDS, values)


def partMatrices(**values):
    return record(PART_MATRICES_FIELDS, values)
