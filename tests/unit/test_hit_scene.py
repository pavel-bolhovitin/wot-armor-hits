"""What the 3D scene shows of a hit."""
from __future__ import absolute_import, division, print_function

from fakes import RECORDER
from records import battle, explosion, point, shot
from sagtary_armor_hits_v2.models import events
from sagtary_armor_hits_v2.models.hits import HitPoint
from sagtary_armor_hits_v2.queries.hit_scene import Burst, ScenePoint, hit_scene
from sagtary_armor_hits_v2.services.interfaces import Shell


def seen(made, server_time, is_visible=1):
    """Add the snapshot of the moment: the recorder 1, 2, 3 m away, turned, its turret and gun."""
    made.add_snapshot(server_time, events.SnapshotSeen.from_dict({
        'camera_rotation_x': 0.1, 'camera_rotation_y': 1.5, 'vehicles': [{
            'battle_player_id': RECORDER, 'is_visible': is_visible, 'is_alive': 1,
            'position_x': 1.0, 'position_y': 2.0, 'position_z': 3.0,
            'rotation_x': 0.01 if is_visible else None,
            'rotation_y': 1.57 if is_visible else None, 'rotation_z': 0.0 if is_visible else None,
            'health': 1000, 'turret_rotation_y': 0.3682 if is_visible else None,
            'gun_rotation_x': -0.0465 if is_visible else None, 'shell_params_switcher': None}]}))
    return made


def scene(record, is_visible=1, gun_shells=()):
    made = seen(battle(record), record.server_time, is_visible)
    return hit_scene(made, made.hits[0], gun_shells)


def test_a_shells_points_with_the_targets_turret_and_gun():
    other = HitPoint(2, None, 0.0, 0.5, 1.0, 0.0, 0.4, 1.2, 2, 4, 2, 100.0)
    assert scene(shot(161.5, points=(point(effect=0), None, other))) == (
        (ScenePoint(1, (0.1, 1.2, 2.3), (0.1, 1.1, 2.1), 0),
         ScenePoint(2, (0.0, 0.5, 1.0), (0.0, 0.4, 1.2), 2)),
        100.0, 0.3682, -0.0465, None)


def test_no_pose_when_the_client_did_not_see_the_target():
    assert scene(shot(161.5), is_visible=0)[2:] == (None, None, None)
    made = battle(shot(161.5))
    assert hit_scene(made, made.hits[0], ())[1:] == (100.0, None, None, None)


def test_a_burst_where_the_target_was():
    assert scene(explosion(161.5)) == (
        (), None, 0.3682, -0.0465,
        Burst((101.9, 8.0, -31.5), (1.0, 2.0, 3.0), (0.01, 1.57, 0.0)))
    assert scene(explosion(161.5), is_visible=0).burst is None


def test_the_caliber_of_a_burst_from_the_high_explosive_shells_of_the_gun():
    shells = (Shell(2, False, 85.0), Shell(1, False, 152.0), Shell(1, True, 152.0))
    assert scene(explosion(161.5), gun_shells=shells).caliber == 152.0
    assert scene(explosion(161.5), gun_shells=shells[:1]).caliber is None


def test_no_caliber_without_points():
    assert scene(shot(161.5, points=(None,))).caliber is None
