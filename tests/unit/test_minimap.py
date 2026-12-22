"""The minimap: the vehicles' places, sides and layers, the shot's line."""
from __future__ import absolute_import, division, print_function

import math

import pytest
from fakes import ALLY, ENEMY, HEAVY, LIGHT, RECORDER
from records import battle, shot
from sagtary_armor_hits_v2.models import events
from sagtary_armor_hits_v2.models.battle import Player, Vehicle, vehicle_type_cd
from sagtary_armor_hits_v2.queries.minimap import minimap_vehicles, shot_line

BOX = ((-500.0, -400.0), (500.0, 600.0))
CLASSES = ('heavyTank', 'SPG', 'mediumTank', 'AT-SPG', 'lightTank')


def seen(player_id, x=0.0, z=0.0, is_visible=1, is_alive=1):
    """A vehicle of a snapshot; when seen its hull is turned by 1.5, its gun by 0.25 on it."""
    return {'battle_player_id': player_id, 'is_visible': is_visible, 'is_alive': is_alive,
            'position_x': x, 'position_y': 2.0, 'position_z': z,
            'rotation_x': 0.0 if is_visible else None, 'rotation_y': 1.5 if is_visible else None,
            'rotation_z': 0.0 if is_visible else None, 'health': 1000,
            'turret_rotation_y': 0.25 if is_visible else None,
            'gun_rotation_x': 0.0 if is_visible else None, 'shell_params_switcher': None}


def shown(made, *vehicles, **classes):
    """The minimap's vehicles of the battle's first hit with the vehicles in its snapshot."""
    hit = made.hits[0]
    made.add_snapshot(hit.server_time, events.SnapshotSeen.from_dict({
        'camera_rotation_x': 0.0, 'camera_rotation_y': 0.0, 'vehicles': list(vehicles)}))
    names = {vehicle_type_cd(HEAVY): 'heavyTank', vehicle_type_cd(LIGHT): 'lightTank'}
    names.update(classes.get('names', {}))
    return minimap_vehicles(made, hit, BOX, lambda type_cd: names.get(type_cd, 'mediumTank'))


def line(hit, hit_dir_yaw, *vehicles):
    """The line of the hit's shot with the vehicles in its snapshot, to 3 decimals."""
    made = battle(hit)
    shown(made, *vehicles)
    found = shot_line(made, made.hits[0], hit_dir_yaw, BOX)
    return found and tuple(tuple(round(value, 3) for value in end) for end in found[:2]) + (
        found.is_ray,)


def test_the_shots_line_from_the_attacker_to_the_target():
    assert line(shot(161.5), 0.0, seen(RECORDER, x=-250.0, z=500.0), seen(ENEMY)) == (
        (0.5, 0.6), (0.25, 0.1), False)


@pytest.mark.parametrize('hit_dir_yaw, end', [
    (0.0, (0.25, 1.0)), (math.pi, (0.25, 0.0)), (math.pi / 2, (0.0, 0.1)),
    (-math.pi / 2, (1.0, 0.1)), (-math.pi / 4, (1.0, 0.85))])
def test_a_ray_against_the_shells_heading_when_the_attacker_is_not_seen(hit_dir_yaw, end):
    assert line(shot(161.5), hit_dir_yaw, seen(RECORDER, x=-250.0, z=500.0)) == (
        (0.25, 0.1), end, True)


def test_a_ray_along_the_gun_when_the_target_is_not_seen():
    # The gun is turned to 1.75: right and a little down.
    dealt = shot(161.5, target=ENEMY, attacker=RECORDER)
    assert line(dealt, None, seen(RECORDER)) == ((0.5, 0.6), (1.0, 0.691), True)


def test_no_line_when_its_way_is_not_known():
    assert line(shot(161.5), 0.0) is None
    assert line(shot(161.5), None, seen(RECORDER)) is None
    assert line(shot(161.5), None, seen(ENEMY, is_visible=0)) is None
    assert line(shot(161.5, attacker=RECORDER), 0.0, seen(RECORDER)) is None
    made = battle(shot(161.5))
    assert shot_line(made, made.hits[0], 0.0, BOX) is None


def test_the_place_on_the_picture_and_the_headings():
    vehicle, = shown(battle(shot(161.5)), seen(RECORDER, x=-250.0, z=500.0))
    assert vehicle == (0.25, 0.1, 'recorder', vehicle_type_cd(HEAVY), 'heavyTank', 1.5, 1.75)


def test_no_headings_of_a_vehicle_the_client_did_not_see():
    vehicle, = shown(battle(shot(161.5)), seen(ALLY, is_visible=0))
    assert vehicle == (0.5, 0.6, 'ally', vehicle_type_cd(LIGHT), 'lightTank', None, None)


def test_no_vehicles_without_a_snapshot():
    made = battle(shot(161.5))
    assert minimap_vehicles(made, made.hits[0], BOX, None) == []


@pytest.mark.parametrize('hit', [shot(161.5), shot(161.5, target=ENEMY, attacker=RECORDER)],
                         ids=['received', 'dealt'])
def test_the_layers_from_the_lowest_one(hit):
    made = battle(hit)
    made.players[0] = made.players[0]._replace(platoon=2)
    # A type for each class; the id is 100 * the team + the place in CLASSES, 9 of no class.
    names, expected = {}, []
    for team in (1, 2):
        for index, class_tag in enumerate(CLASSES):
            player_id = 100 * team + index
            made.players.append(Player(player_id, 0, '', '', team, 0))
            descriptor = '01%02x00' % (16 * (index + 1))
            names[vehicle_type_cd(descriptor)] = class_tag
            made.vehicles.append(Vehicle(player_id, 100.0, descriptor, 1000))
            expected.append(player_id)
        made.players.append(Player(100 * team + 9, 0, '', '', team, 0))
    made.players.append(Player(300, 0, '', '', 1, 2))
    ids = [ENEMY, 300, 204, 109, 101, RECORDER, 209, 103, 200, 202, 100, 104, 203, 102, 201]
    # The place tells the vehicle: x is its id.
    vehicles = shown(made, *[seen(shown_id, x=float(place))
                             for place, shown_id in enumerate(ids)], names=names)
    drawn = [ids[int(round(vehicle.x * 1000 - 500))] for vehicle in vehicles]
    assert sorted(drawn[:2]) == [109, 209]
    assert drawn[2:] == expected + [300, ENEMY, RECORDER]


def test_a_platoon_of_the_enemies_with_the_same_number_is_not_the_recorders():
    made = battle(shot(161.5))
    for index in range(3):
        made.players[index] = made.players[index]._replace(platoon=1)
    assert [vehicle.side for vehicle in shown(made, seen(ENEMY), seen(ALLY))] == [
        'squadman', 'enemy']


def test_a_destroyed_vehicle_only_of_the_hits_players():
    made = battle(shot(161.5, target=ENEMY, attacker=RECORDER))
    assert [vehicle.side for vehicle in shown(
        made, seen(RECORDER, is_alive=0), seen(ENEMY, is_alive=0), seen(ALLY, is_alive=0))] == [
            'enemy', 'recorder']


def test_a_type_learned_after_the_hit_is_not_known_at_it():
    made = battle(shot(99.0))
    vehicle, = shown(made, seen(ALLY))
    assert (vehicle.vehicle_type_cd, vehicle.class_tag) == (None, None)
