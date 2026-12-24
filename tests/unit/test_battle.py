from __future__ import absolute_import, division, print_function

import json

import pytest
from fakes import (ALLY, ENEMY, HEAVY, LIGHT, MEDIUM, PLAYERS, RECORDER, Mod, avatar_ready,
                   player_seen, players_changed, shot, whole_battle)
from sagtary_armor_hits_v2.models import events
from sagtary_armor_hits_v2.models.battle import Battle, vehicle_type_cd


def vehicles_of(battle, battle_player_id):
    return [(vehicle.vehicle_descriptor, vehicle.server_time) for vehicle in battle.vehicles
            if vehicle.battle_player_id == battle_player_id]


@pytest.mark.parametrize('descriptor, type_cd', [
    ('011401', 1 + (0 << 4) + (0x14 << 8)),
    ('110501', 1 + (1 << 4) + (0x05 << 8)),
    # The type id takes the third byte with the header's flag 2.
    ('030502', 1 + (0 << 4) + (0x0205 << 8)),
])
def test_vehicle_type_cd(descriptor, type_cd):
    assert vehicle_type_cd(descriptor + 'ffff') == type_cd


def test_the_recorder_is_the_first_player():
    battle = Mod().handle(avatar_ready(players=(PLAYERS[1], PLAYERS[2], PLAYERS[0])))
    assert [(known.battle_player_id, known.is_recorder) for known in battle.players] == [
        (RECORDER, True), (ENEMY, False), (ALLY, False)]
    assert battle.recorder.name == 'Recorder'


def test_a_vehicle_of_another_type_is_added():
    battle = Mod().handle(avatar_ready(), players_changed(200.0, player_seen(ENEMY, LIGHT)))
    assert vehicles_of(battle, ENEMY) == [(MEDIUM, 100.0), (LIGHT, 200.0)]


def test_the_same_type_with_optional_devices_is_not_added():
    battle = Mod().handle(avatar_ready(),
                          players_changed(200.0, player_seen(ENEMY, MEDIUM + '04aabb')))
    assert vehicles_of(battle, ENEMY) == [(MEDIUM, 100.0)]


def test_a_vehicle_hidden_by_the_fog_of_war_is_added_when_it_is_known():
    battle = Mod().handle(avatar_ready(players=(PLAYERS[0], player_seen(ENEMY, None))),
                          players_changed(150.0, player_seen(ENEMY, None)),
                          players_changed(200.0, player_seen(ENEMY, HEAVY)))
    assert vehicles_of(battle, ENEMY) == [(HEAVY, 200.0)]


@pytest.mark.parametrize('old, new, merged', [
    ('Name', None, 'Name'), ('Name', '', 'Name'), ('Name', 'Other', 'Other'),
    (None, '', ''), ('', None, ''),
])
def test_a_known_value_is_not_lost(old, new, merged):
    battle = Mod().handle(avatar_ready(players=(PLAYERS[0], player_seen(ENEMY, name=old))),
                          players_changed(200.0, player_seen(ENEMY, name=new)))
    assert battle.players[1].name == merged


def test_start_and_end():
    battle = Mod().handle(*whole_battle())
    assert battle.start_server_time == 120.0
    assert battle.started_at == 1765012320.0
    assert battle.end_server_time == 545.3
    assert battle.time_limit == 900.0


def test_the_start_is_in_milliseconds():
    battle = Mod().handle(avatar_ready(), events.ArenaPeriodChanged(
        avatar_ready().arena_unique_id, 59983.647, 'battle', 60883.6, 900, 1797452765.743))
    assert (battle.start_server_time, battle.started_at) == (59983.6, 1797452765.696)


@pytest.mark.parametrize('winner_team, team_result', [(0, 'draw'), (1, 'win'), (2, 'lose')])
def test_result_by_the_winner(winner_team, team_result):
    finished = events.RoundFinished(avatar_ready().arena_unique_id, 500.0, winner_team, 1)
    battle = Mod().handle(avatar_ready(), finished)
    assert battle.team_result == team_result


@pytest.mark.parametrize('is_winner, team_result', [(0, 'draw'), (1, 'win'), (-1, 'lose')])
def test_result_by_the_battle_results(is_winner, team_result):
    results = events.BattleResultsReceived(avatar_ready().arena_unique_id, None, is_winner)
    assert Mod().handle(avatar_ready(), results).team_result == team_result


def test_the_first_result_stays():
    arena = avatar_ready().arena_unique_id
    battle = Mod().handle(avatar_ready(), events.RoundFinished(arena, 500.0, 1, 1),
                          events.BattleResultsReceived(arena, None, -1))
    assert battle.team_result == 'win'


def test_hits_of_one_moment_have_one_snapshot():
    battle = Mod().handle(avatar_ready(), shot(301.5),
                          shot(301.5, target=ENEMY, attacker=RECORDER), shot(302.0))
    assert len(battle.hits) == 3
    assert [snapshot.server_time for snapshot in battle.snapshots] == [301.5, 302.0]


def test_records_keep_the_time_and_the_player_of_the_call():
    battle = Mod().handle(*whole_battle())
    assert battle.battle_events[0][:3] == (301.5, RECORDER, 10)
    assert battle.vehicle_ammo[0][:3] == (121.0, RECORDER, 1290)
    assert battle.damage_infos[0][:3] == (301.6, RECORDER, 167)
    assert battle.shot_results[0][:3] == (302.4, ENEMY, 1048848)


def test_the_data_of_the_ally_the_dead_recorder_watches_are_not_kept():
    arena = avatar_ready().arena_unique_id
    battle = Mod().handle(
        avatar_ready(),
        events.AmmoChanged(arena, 400.0, ALLY, (events.AmmoSeen(1290, 29, 1, 0, 0.0, -1, 0),)),
        # The other vehicle of a record can be the recorder's: the record is still the ally's.
        events.BattleEventsReceived(
            arena, 401.0, ALLY, (events.BattleEventSeen(10, RECORDER, 2243011773726992, 1),)),
        events.HitDirectionShown(arena, 401.0, -1.8, RECORDER, 240, 0, 0, 0, ALLY, 0),
        events.DamageInfoChanged(
            arena, 401.0, ALLY, (events.DamageInfoSeen(167, 4, RECORDER, 0, 0),)))
    assert len(battle.vehicle_ammo) == len(battle.battle_events) == 0
    assert len(battle.hit_directions) == len(battle.damage_infos) == 0


def test_only_the_vehicles_the_recorder_destroyed_are_kept():
    arena = avatar_ready().arena_unique_id
    battle = Mod().handle(avatar_ready(),
                          events.VehicleDestroyed(arena, 400.0, ENEMY, -13, RECORDER, 0),
                          events.VehicleDestroyed(arena, 401.0, RECORDER, 0, ENEMY, 0))
    assert list(battle.vehicle_deaths) == [(400.0, ENEMY, -13, RECORDER, 0)]


def test_a_battle_without_destroyed_vehicles_has_no_list_of_them():
    battle = Mod().handle(avatar_ready())
    data = json.loads(json.dumps(battle.to_dict()))
    assert 'vehicle_deaths' not in data
    assert Battle.from_dict(data) == battle


def test_json_form():
    battle = Mod().handle(*whole_battle())
    data = json.loads(json.dumps(battle.to_dict()))
    assert Battle.from_dict(data) == battle
    assert Battle.from_dict(data) != Mod().handle(avatar_ready())
    assert list(battle.to_dict())[:4] == ['client_version', 'client_realm', 'battle', 'players']
    assert list(battle.to_dict()['hits'])[:2] == ['kind', 'server_time']
    # A point the client could not decode: a row of null.
    points = data['hits']['hit_points']
    assert [points[name][1] for name in ('hit_index', 'part_index', 'caliber')] == [0, None, None]
    assert battle.hits[0].hit_points[1] is None
    # Records of numbers are columns: {field: list}.
    assert data['players']['is_recorder'] == [1, 0, 0]
    assert list(battle.to_dict()['shot_results']) == [
        'server_time', 'target_battle_player_id', 'hit_flags', 'gun_installation_index']
