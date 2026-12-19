from __future__ import absolute_import, division, print_function

import json

import pytest
from sagtary_armor_hits_v2.models import events
from sagtary_armor_hits_v2.models.snapshots import Snapshots

VISIBLE = {
    'battle_player_id': 538697516, 'is_visible': 1, 'is_alive': 1,
    'position_x': 102.4, 'position_y': 8.1, 'position_z': -33.0,
    'rotation_x': 0.02, 'rotation_y': 1.571, 'rotation_z': 0.0, 'health': -5,
    'turret_rotation_y': 0.3682, 'gun_rotation_x': -0.0465, 'shell_params_switcher': {
        'status': {'state': 1, 'end_time': 0.0},
        'public_status': {'is_active': 1, 'last_active_shot_timestamp': 301.4}}}
MINIMAP = {
    'battle_player_id': 7, 'is_visible': 0, 'is_alive': 0,
    'position_x': 240.0, 'position_y': 0.0, 'position_z': 115.5,
    'rotation_x': None, 'rotation_y': None, 'rotation_z': None, 'health': None,
    'turret_rotation_y': None, 'gun_rotation_x': None, 'shell_params_switcher': None}


def seen(*vehicles):
    return events.SnapshotSeen.from_dict(
        {'camera_rotation_x': 0.12, 'camera_rotation_y': 1.45, 'vehicles': list(vehicles)})


def snapshots_of(*moments):
    snapshots = Snapshots()
    for server_time, vehicles in moments:
        snapshots.add(server_time, seen(*vehicles))
    return snapshots


def test_a_snapshot_is_read_as_it_was_added():
    snapshots = snapshots_of((301.5, [VISIBLE, MINIMAP]), (302.0, []), (303.0, [MINIMAP]))
    assert len(snapshots) == 3
    first = snapshots[0]
    assert (first.server_time, first.camera_rotation_x, first.camera_rotation_y) == (
        301.5, 0.12, 1.45)
    assert [vehicle.to_dict() for vehicle in first.vehicles] == [VISIBLE, MINIMAP]
    assert snapshots[1].vehicles == ()
    assert snapshots[-1] == snapshots[2]
    assert [snapshot.server_time for snapshot in snapshots] == [301.5, 302.0, 303.0]


def test_the_snapshot_of_a_moment():
    snapshots = snapshots_of((301.5, [VISIBLE]), (302.0, []), (303.0, [MINIMAP]))
    assert snapshots.at(302.0) == snapshots[1]
    assert [snapshots.at(server_time) for server_time in (301.0, 302.5, 304.0)] == [None] * 3


@pytest.mark.parametrize('index', [3, -4])
def test_a_snapshot_out_of_range_is_an_index_error(index):
    snapshots = snapshots_of((301.5, []), (302.0, []), (303.0, []))
    with pytest.raises(IndexError):
        snapshots[index]


def test_a_moment_has_one_snapshot():
    snapshots = snapshots_of((301.5, [VISIBLE]), (301.5, [MINIMAP]))
    assert [len(snapshot.vehicles) for snapshot in snapshots] == [1]


def test_the_json_data_are_columns():
    data = snapshots_of((301.5, [VISIBLE, MINIMAP]), (302.0, [MINIMAP])).to_dict()
    assert list(data) == ['server_time', 'camera_rotation_x', 'camera_rotation_y', 'vehicles']
    assert data['server_time'] == [301.5, 302.0]
    vehicles = data['vehicles']
    assert vehicles['snapshot_index'] == [0, 0, 1]
    assert vehicles['health'] == [-5, None, None]
    assert vehicles['rotation_y'] == [1.571, None, None]
    assert vehicles['shell_params_switcher'] == [VISIBLE['shell_params_switcher'], None, None]
    again = Snapshots.from_dict(json.loads(json.dumps(data)))
    assert again.to_dict() == data


def test_columns_of_different_lengths_are_a_value_error():
    data = snapshots_of((301.5, [VISIBLE])).to_dict()
    data['vehicles']['health'].append(1)
    with pytest.raises(ValueError):
        Snapshots.from_dict(data)


def test_vehicles_of_no_snapshot_are_a_value_error():
    data = snapshots_of((301.5, [VISIBLE])).to_dict()
    data['vehicles']['snapshot_index'] = [1]
    with pytest.raises(ValueError):
        Snapshots.from_dict(data)


def test_an_unknown_column_is_a_type_error():
    data = snapshots_of((301.5, [VISIBLE])).to_dict()
    data['vehicles']['position'] = [[102.4, 8.1, -33.0]]
    with pytest.raises(TypeError):
        Snapshots.from_dict(data)
