"""queries.known_vehicles: a battle of another version of the game."""
from __future__ import absolute_import, division, print_function

from fakes import (ALLY, ENEMY, HEAVY, LIGHT, RECORDER, FakeVehicleItems, Mod, player_seen,
                   players_changed, whole_battle)
from sagtary_armor_hits_v2.queries.known_vehicles import with_known_vehicles


def test_a_battle_of_known_vehicles_is_itself():
    battle = Mod().handle(*whole_battle())
    assert with_known_vehicles(battle, FakeVehicleItems()) is battle


def test_all_the_vehicles_of_a_player_with_one_not_known_go():
    mod = Mod()
    mod.handle(*whole_battle())
    battle = mod.handle(players_changed(400.0, player_seen(ENEMY, '01ff01', 'Enemy', team=2)))
    count = len(battle.vehicles)
    shown = with_known_vehicles(battle, FakeVehicleItems())
    assert [(vehicle.battle_player_id, vehicle.vehicle_descriptor)
            for vehicle in shown.vehicles] == [(RECORDER, HEAVY), (ALLY, LIGHT)]
    assert (len(battle.vehicles), shown.hits) == (count, battle.hits)
