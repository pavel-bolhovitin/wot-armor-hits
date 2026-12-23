"""What the panel of the chosen hit shows besides its row: the distance, the damaged devices."""
from __future__ import absolute_import, division, print_function

from fakes import ENEMY, HEAVY, RECORDER, FakeVehicleItems
from records import battle, damage_info, direction, shot
from sagtary_armor_hits_v2.models import events
from sagtary_armor_hits_v2.queries.hit_rows import hit_rows

# The bits of the crits mask: 12 modules critical, 12 destroyed, the crew's roles.
AMMO_BAY, TRACK, GUN, STUN, WHEEL = 1 << 1, 1 << 4, 1 << 5, 1 << 8, 1 << 9
DESTROYED_TRACK, DESTROYED_GUN = 1 << 16, 1 << 17
LOADER = 1 << 28


def damage(crits, *infos):
    """The damaged devices of a hit on the recorder; infos: (extra index, code)."""
    made = battle(shot(161.5), direction(161.5, crits=crits),
                  *[damage_info(161.5, code=code, extra_index=index) for index, code in infos])
    row, = hit_rows(made, FakeVehicleItems())
    return row.details.device_damage


def distance(**positions):
    """The distance of a hit; positions: (x, y, z, whether the client has the entity)."""
    made = battle(shot(161.5))
    made.add_snapshot(161.5, events.SnapshotSeen.from_dict({
        'camera_rotation_x': 0.0, 'camera_rotation_y': 0.0, 'vehicles': [{
            'battle_player_id': {'attacker': ENEMY, 'target': RECORDER}[name],
            'is_visible': is_visible, 'is_alive': 1, 'position_x': x, 'position_y': y,
            'position_z': z, 'rotation_x': None, 'rotation_y': None, 'rotation_z': None,
            'health': None, 'turret_rotation_y': None, 'gun_rotation_x': None,
            'shell_params_switcher': None}
            for name, (x, y, z, is_visible) in positions.items()]}))
    row, = hit_rows(made, FakeVehicleItems())
    return row.details.distance


def test_the_kinds_of_the_mask():
    assert damage(AMMO_BAY | DESTROYED_GUN | LOADER) == (
        (('ammoBay', 'critical'), ('gun', 'destroyed'), ('loader', 'critical')), ())
    assert damage(STUN) == ((), ())


def test_a_track_and_a_wheel_are_the_chassis_in_its_worst_state():
    assert damage(TRACK).kinds == (('chassis', 'critical'),)
    assert damage(WHEEL | DESTROYED_TRACK).kinds == (('chassis', 'destroyed'),)
    assert damage(GUN | DESTROYED_GUN).kinds == (('gun', 'destroyed'),)


def test_the_infos_tell_the_devices_apart():
    assert damage(TRACK | LOADER, (1, 4), (3, 7)) == (
        (('chassis', 'destroyed'), ('loader', 'critical')),
        (('leftTrack0', 'destroyed'), ('loader2', 'critical')))
    assert damage(WHEEL, (4, 3)).devices == (('wheel3', 'critical'),)


def test_the_worst_state_of_a_device():
    assert damage(GUN, (5, 4), (5, 3)).devices == (('gun', 'destroyed'),)


def test_an_info_of_another_shell_of_the_moment():
    assert damage(TRACK, (5, 3)) == ((('chassis', 'critical'),), ())


def test_an_info_without_a_module():
    assert damage(TRACK, (6, 25)).devices == ()
    assert damage(TRACK, (6, 3)).devices == ()


def test_no_damage_told_without_the_hit_indicator_and_of_another_vehicle():
    row, = hit_rows(battle(shot(161.5)), FakeVehicleItems())
    assert row.details.device_damage == ((), ())
    row, = hit_rows(battle(shot(161.5, target=ENEMY, attacker=RECORDER)), FakeVehicleItems())
    assert (row.details.attacker_name, row.details.target_name, row.details.device_damage) == (
        'Recorder', 'Enemy', None)
    made = battle(shot(161.5))
    made.vehicles = [vehicle for vehicle in made.vehicles if vehicle.vehicle_descriptor != HEAVY]
    row, = hit_rows(made, FakeVehicleItems())
    assert row.details.device_damage is None


def test_the_distance():
    assert distance(attacker=(2.0, 3.0, 6.0, 1), target=(0.0, 0.0, 0.0, 1)) == 7.0
    # Without its entity the client knows no height of a vehicle.
    assert distance(attacker=(3.0, 0.0, 4.0, 0), target=(0.0, 80.0, 0.0, 1)) == 5.0
    assert distance(target=(0.0, 0.0, 0.0, 1)) is None
    assert distance(attacker=(0.0, 0.0, 0.0, 1)) is None
