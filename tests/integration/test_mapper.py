# -*- coding: utf-8 -*-
from __future__ import absolute_import, division, print_function

import pytest
from client_stubs import ArenaPeriod, Array, FixedDict, Vector3, Vehicle, hit_point
from sagtary_armor_hits_v2.game import mapper


def shot(vehicle, attacker_id, *points):
    return shot_with_damage(240, vehicle, attacker_id, *points)


def shot_with_damage(damage, vehicle, attacker_id, *points):
    return mapper.shot_damage_shown(
        1, 301.5, vehicle, attacker_id, points, 3, 0, damage, 1, False, 950.0, 0)


def explosion(damage, vehicle, attacker_id):
    return mapper.explosion_damage_shown(
        1, 301.5, vehicle, attacker_id, (101.9, 8.0, -31.5), 5, damage, 1, 0)


def seen_by_id(records):
    return {record.battle_player_id: record for record in records}


def test_avatar_ready(client):
    event = mapper.avatar_ready(1, 100.0)
    assert (event.client_version, event.client_realm) == ('v.2.4.2.1 #1011', 'EU')
    assert (event.recorder_id, event.is_replay) == (client.RECORDER, False)
    enemy = seen_by_id(event.players)[client.ENEMY]
    assert (enemy.name, enemy.team, enemy.platoon) == (u'Враг', 2, 1)
    assert enemy.vehicle == ('110501', 1650)


def test_the_recorder_is_there_without_the_list(client):
    client.arena.vehicles.clear()
    client.entities.clear()
    recorder, = mapper.avatar_ready(1, 100.0).players
    assert recorder == (client.RECORDER, None, None, None, None, None)


def test_a_vehicle_the_list_hides_is_read_from_its_entity(client):
    client.arena.vehicles[client.ENEMY].update(vehicleType=None, maxHealth=0)
    client.arena.vehicles[client.ALLY].update(vehicleType=None, maxHealth=0)
    players = seen_by_id(mapper.player_list_received(1, 130.0).players)
    assert players[client.ENEMY].vehicle == ('110501', 1650)
    assert players[client.ALLY].vehicle is None


def test_shot(client):
    event = shot(client.recorder, client.ENEMY,
                 hit_point(1), hit_point(-2), hit_point(5), hit_point(None))
    assert event.target_battle_player_id == client.RECORDER
    assert event.attacker_battle_player_id == client.ENEMY
    assert sorted(seen_by_id(event.players)) == [client.RECORDER, client.ENEMY]
    static, dynamic, dynamic_by_id, unknown = event.hit_points
    assert (static.part_index, static.parent_part_index) == (1, None)
    assert (dynamic.part_index, dynamic.parent_part_index) == (-2, None)
    assert (dynamic_by_id.part_index, dynamic_by_id.parent_part_index) == (5, 0)
    assert (static.start_x, static.start_y, static.start_z) == (0.1, 1.2, 2.3)
    assert unknown is None


def test_the_points_of_a_vehicle_not_started_cannot_be_decoded(client):
    client.enemy.isStarted = False
    client.enemy.appearance = None
    event = shot(client.enemy, client.RECORDER, hit_point(), hit_point())
    assert event.hit_points == (None, None)
    assert client.ENEMY not in seen_by_id(event.snapshot.vehicles)


def test_a_hit_without_an_attacker(client):
    assert list(seen_by_id(shot(client.recorder, 0).players)) == [client.RECORDER]


@pytest.mark.parametrize('hit', [shot_with_damage, explosion])
def test_a_hit_without_the_recorder_is_no_event(client, hit):
    assert hit(240, client.enemy, client.ALLY) is None
    assert hit(240, client.enemy, 0) is None
    assert hit(240, client.enemy, client.RECORDER) is not None
    assert hit(240, client.recorder, client.ENEMY) is not None


def test_a_hit_on_a_vehicle_that_is_no_player(client):
    stranger = Vehicle(99)
    stranger.isStarted = False
    seen = seen_by_id(shot(stranger, client.RECORDER).players)[99]
    assert (seen.name, seen.team, seen.vehicle) == (None, None, None)


@pytest.mark.parametrize('hit', [shot_with_damage, explosion])
@pytest.mark.parametrize('damage, is_crew_active, health, is_hit', [
    (240, 1, 240, True),
    (0, 1, 1450, True),
    # The shell that kills the crew, then one on the vehicle with no crew, or drowned.
    (240, 0, 1450, True),
    (0, 0, 1210, False),
    (0, 1, 0, False),
    (0, 0, -5, False),
])
def test_a_hit_on_a_destroyed_vehicle_is_no_event(client, hit, damage, is_crew_active, health,
                                                  is_hit):
    client.enemy.isCrewActive, client.enemy.health = is_crew_active, health
    assert (hit(damage, client.enemy, client.RECORDER) is not None) == is_hit


@pytest.mark.parametrize('hit_flags, kept', [
    ([1048592], [1048592]),
    # 2: the vehicle was dead before the shot. Each result of a call is looked at by itself.
    ([1048848, 1048850, 1048593], [1048848, 1048593]),
    ([2097154], []),
])
def test_a_shot_result_on_a_destroyed_vehicle_is_left_out(client, hit_flags, kept):
    results = [FixedDict(vehicleID=client.ENEMY, hitFlags=flags, gunInstallationIndex=0)
               for flags in hit_flags]
    event = mapper.shot_results_shown(1, 301.5, client.avatar, results)
    assert [result.hit_flags for result in event.results] == kept


def test_only_a_vehicle_the_recorder_destroyed_is_an_event(client):
    def changed(health, attacker_id):
        return mapper.vehicle_destroyed(1, 301.5, client.enemy, health, 240, attacker_id, 0, 0)

    assert changed(-13, client.RECORDER) == (1, 301.5, client.ENEMY, -13, client.RECORDER, 0)
    assert changed(0, client.RECORDER).health == 0
    assert changed(10, client.RECORDER) is None
    assert changed(-13, client.ALLY) is None


def test_snapshot(client):
    client.recorder.dynamicComponents['shellParamsSwitcherController'] = FixedDict(
        status=FixedDict(state=1, endTime=0.0),
        publicStatus=FixedDict(isActive=1, lastActiveShotTimestamp=301.4))
    client.enemy.dynamicComponents['shellParamsSwitcherController'] = FixedDict(
        status=None, publicStatus=None)
    client.arena.vehicles[client.ALLY]['isAlive'] = 0
    snapshot = shot(client.recorder, client.ENEMY).snapshot
    assert (snapshot.camera_rotation_x, snapshot.camera_rotation_y) == (0.12, 1.45)
    vehicles = seen_by_id(snapshot.vehicles)
    recorder, ally = vehicles[client.RECORDER], vehicles[client.ALLY]
    assert (recorder.is_visible, recorder.is_alive, recorder.health) == (1, 1, 1450)
    assert recorder[3:9] == (102.4, 8.1, -33.0, 0.02, 1.571, 0.0)
    # The example of v2-refactor-plan.md.
    assert recorder.turret_rotation_y == pytest.approx(0.368, abs=1e-3)
    assert recorder.gun_rotation_x == pytest.approx(-0.047, abs=1e-3)
    assert recorder.shell_params_switcher == ((1, 0.0), (True, 301.4))
    assert vehicles[client.ENEMY].shell_params_switcher == (None, None)
    assert ally[:6] == (client.ALLY, 0, False, 240.0, 0, 115.5)
    assert set(ally[6:]) == {None}


def test_the_last_health_of_a_vehicle_the_client_does_not_see(client):
    def health():
        ally = seen_by_id(shot(client.recorder, client.ENEMY).snapshot.vehicles)[client.ALLY]
        assert ally.is_visible == 0
        return ally.health
    assert health() == 1650
    client.controllers.battleField.setVehicleHealth(client.ALLY, 700)
    # Of a vehicle it sees the health is the vehicle's own.
    client.controllers.battleField.setVehicleHealth(client.RECORDER, 700)
    assert health() == 700
    vehicles = seen_by_id(shot(client.recorder, client.ENEMY).snapshot.vehicles)
    assert vehicles[client.RECORDER].health == 1450
    client.arena.vehicles[client.ALLY]['isAlive'] = 0
    assert health() is None
    client.arena.vehicles[client.ALLY]['isAlive'] = 1
    client.controllers.battleField = None
    assert health() is None


def test_the_numbers_of_the_client_keep_what_they_carry(client):
    # The places of v2-refactor-plan.md: float32 of the client and the packing of the server.
    client.recorder.position = Vector3(97.82526397705078, 6.281252384185791, 391.36517333984375)
    client.recorder.pitch, client.recorder.yaw, client.recorder.roll = (
        -0.009213339537382126, 1.4143317937850952, -7.166978548411862e-07)
    point = FixedDict(networkID=0, segment=1, params=2, decoded=(
        1, 4, Vector3(0.12345678, 1.2, 2.3), Vector3(0.1, 1.1, 2.0999999), 4, 0,
        83.80000000000001))
    event = mapper.shot_damage_shown(
        1, 301.5, client.recorder, client.ENEMY, (point,), 3, 0, 240, 1, False, 1033.6513671875, 0)
    recorder = seen_by_id(event.snapshot.vehicles)[client.RECORDER]
    assert recorder[3:9] == (97.8253, 6.2813, 391.3652, -0.00921, 1.41433, 0.0)
    assert (recorder.turret_rotation_y, recorder.gun_rotation_x) == (0.3682, -0.0465)
    point, = event.hit_points
    assert point[2:8] == (0.1235, 1.2, 2.3, 0.1, 1.1, 2.1)
    assert point.caliber == 83.8
    assert event.shell_velocity == 1033.65
    center = Vector3(101.91234567, 8.0, -31.5)
    event = mapper.explosion_damage_shown(1, 301.5, client.enemy, client.RECORDER, center, 5, 10,
                                          1, 0)
    assert (event.center_x, event.center_y, event.center_z) == (101.9123, 8.0, -31.5)
    event = mapper.hit_direction_shown(1, 301.5, client.own_vehicle, FixedDict(
        hitDirYaw=-1.8026505708694458, attackerID=client.ENEMY, damage=240, crits=0, isBlocked=0,
        isShellHE=0, damagedID=client.RECORDER, attackReasonID=0))
    assert event.hit_dir_yaw == -1.80265


def test_a_vehicle_of_an_unknown_place_is_not_in_the_snapshot(client):
    client.arena.positions.clear()
    snapshot = shot(client.recorder, client.ENEMY).snapshot
    assert sorted(seen_by_id(snapshot.vehicles)) == [client.RECORDER, client.ENEMY]


@pytest.mark.parametrize('period, name', [
    (ArenaPeriod.PREBATTLE, 'prebattle'), (ArenaPeriod.BATTLE, 'battle'),
    (ArenaPeriod.AFTERBATTLE, 'after_battle')])
def test_period(client, period, name):
    event = mapper.arena_period_changed(1, 120.5, period, 1020.0, 900.0, None)
    assert (event.period, event.period_end_time, event.period_length) == (name, 1020.0, 900.0)


def test_the_times_of_the_client_are_in_milliseconds(client):
    client.recorder.dynamicComponents['shellParamsSwitcherController'] = FixedDict(
        status=FixedDict(state=1, endTime=60036.05428636737),
        publicStatus=FixedDict(isActive=1, lastActiveShotTimestamp=5.6e-09))
    recorder = seen_by_id(shot(client.recorder, 0).snapshot.vehicles)[client.RECORDER]
    switcher = recorder.shell_params_switcher
    assert switcher.status.end_time == 60036.054
    assert switcher.public_status.last_active_shot_timestamp == 0.0
    event = mapper.ammo_changed(1, 120.5, client.own_vehicle, Array(FixedDict(
        compactDescr=1290, quantity=29, quantityInClip=1, previousStage=0,
        endTime=60036.05428636737, totalTime=90, index=0)))
    assert (event.ammo[0].end_time, event.ammo[0].total_time) == (60036.054, 90)
    event = mapper.arena_period_changed(1, 120.5, 3, 60883.60000001, 900, None)
    assert (event.period_end_time, event.period_length) == (60883.6, 900)
