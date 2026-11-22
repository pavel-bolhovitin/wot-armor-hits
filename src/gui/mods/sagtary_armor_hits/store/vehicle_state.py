# -*- coding: utf-8 -*-
"""The state of a vehicle as the client has it at a call: what a hit keeps of its two vehicles (hits.py).

Each function makes one record from all its fields, in the file's order: a field missing or unknown is a TypeError."""
from collections import OrderedDict


def vehicleState(id, isAlive, health, position, matrix, aimParams, partMatrices):
    # A vehicle at a call; a value the client cannot tell is None.
    return OrderedDict((
        ('id', id),                         # the vehicle's entity id: its arena vehicleID
        ('isAlive', isAlive),               # Vehicle.isAlive()
        ('health', health),                 # Vehicle.health
        ('position', position),             # Vehicle.position, in the world
        ('matrix', matrix),                 # Vehicle.matrix, in the world
        ('aimParams', aimParams),           # Vehicle.getAimParams(): turret yaw, gun pitch; None without its model
        ('partMatrices', partMatrices),     # partMatrices(); None without its model
    ))


def partMatrices(chassis, hull, turret, gun):
    # The world matrix of each part's node the client puts the hit effects on (its points' space),
    # compoundModel.node; None when the client has none.
    return OrderedDict((
        ('chassis', chassis),
        ('hull', hull),
        ('turret', turret),
        ('gun', gun),
    ))
