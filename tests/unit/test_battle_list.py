"""queries.battle_list: the battles the page lists."""
from __future__ import absolute_import, division, print_function

from fakes import (ALLY, ENEMY, HEAVY, LIGHT, MEDIUM, PLAYERS, RECORDER, Mod, avatar_ready,
                   player_seen, players_changed, whole_battle)
from sagtary_armor_hits_v2.models.battle import vehicle_type_cd
from sagtary_armor_hits_v2.queries.battle_list import BattleListItem, battle_list

OTHER_ARENA = 42


def test_the_newest_battle_first():
    mod = Mod()
    mod.handle(avatar_ready(arena_unique_id=OTHER_ARENA))
    mod.handle(*whole_battle())
    first, second = battle_list(mod.repository.all())
    assert first == BattleListItem(whole_battle()[0].arena_unique_id, 1245,
                                   (vehicle_type_cd(HEAVY),), 1765012320.0, 'win')
    assert second == BattleListItem(OTHER_ARENA, 1245, (vehicle_type_cd(HEAVY),), None, None)


def test_the_recorders_vehicles_once_each_in_their_order():
    # A respawn mode: the recorder changes the vehicle and comes back to the first one.
    battle = Mod().handle(
        avatar_ready(),
        players_changed(200.0, player_seen(RECORDER, MEDIUM), *PLAYERS[1:]),
        players_changed(300.0, player_seen(RECORDER, HEAVY), player_seen(ENEMY, LIGHT)),
        players_changed(400.0, player_seen(RECORDER, LIGHT), player_seen(ALLY, HEAVY)))
    item, = battle_list([battle])
    assert item.vehicle_type_cds == tuple(vehicle_type_cd(descriptor)
                                          for descriptor in (HEAVY, MEDIUM, LIGHT))


def test_no_battles():
    assert battle_list([]) == []
