"""A battle without the vehicles the client does not have."""
from __future__ import absolute_import, division, print_function

from copy import copy


def with_known_vehicles(battle, items):
    """Return the battle as the page can show it: a vehicle the client does not have (a battle of
    another version of the game) is one not known.

    All the vehicles of its player go: with only that one gone the player would have the one
    before it in its place. The battle itself does not change. items:
    services.interfaces.VehicleItems.
    """
    vehicles = list(battle.vehicles)
    players = {vehicle.battle_player_id for vehicle in vehicles
               if not items.has_vehicle(vehicle.vehicle_descriptor)}
    if not players:
        return battle
    shown = copy(battle)
    shown.vehicles = [vehicle for vehicle in vehicles if vehicle.battle_player_id not in players]
    return shown
