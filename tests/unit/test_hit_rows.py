"""What the hits list shows of each hit."""
from __future__ import absolute_import, division, print_function

from fakes import ALLY, ENEMY, HEAVY, LIGHT, MEDIUM, RECORDER, FakeVehicleItems
from records import (CRIT, HOLLOW_CHARGE, KILLED, LOG_ARMOR_PIERCING, LOG_HE_MODERN, MODULE,
                     PIERCED, RECEIVED_DAMAGE, ammo, battle, damage_info, direction, event,
                     explosion, point, shot, shot_result, snapshot)
from sagtary_armor_hits_v2.models.battle import Vehicle
from sagtary_armor_hits_v2.queries.hit_rows import (BLOCKED, CALIBRATED, DAMAGE, DEALT,
                                                    NO_DAMAGE, RECEIVED, RICOCHET, STANDARD,
                                                    hit_rows)

ITEMS = FakeVehicleItems()


def rows(*records, **fields):
    return hit_rows(battle(*records, **fields), ITEMS)


def row(*records, **fields):
    first, = rows(*records, **fields)
    return first


def test_a_hit_on_the_recorder():
    hit = row(shot(161.5))
    assert hit._asdict() == {
        'hit_index': 0, 'side': RECEIVED, 'battle_time': 61.5, 'time_left': None,
        'result': DAMAGE, 'is_kill': False, 'damage': 240, 'crits': None,
        'has_crits': False, 'shell_kind': 'ARMOR_PIERCING', 'is_gold_shell': False,
        'shell_mode': None, 'other_battle_player_id': ENEMY, 'other_name': 'Enemy',
        'other_vehicle_type_cd': 1297, 'attacker_vehicle_type_cd': 1297,
        'attacker_vehicle_descriptor': MEDIUM, 'target_vehicle_descriptor': HEAVY,
        'is_friendly_fire': False, 'hit_dir_yaw': None, 'scene': hit.scene,
        'details': hit.details}
    assert hit.details == ('Enemy', 'Recorder', None, ((), ()), None)
    assert hit.scene.points[0].part_index == 1


def test_a_hit_by_the_recorder():
    hit = row(shot(161.5, target=ENEMY, attacker=RECORDER))
    assert (hit.side, hit.other_battle_player_id, hit.other_name, hit.other_vehicle_type_cd,
            hit.attacker_vehicle_type_cd, hit.attacker_vehicle_descriptor,
            hit.target_vehicle_descriptor, hit.crits) == (
        DEALT, ENEMY, 'Enemy', 1297, 5121, HEAVY, MEDIUM, None)


def test_the_hits_in_time_order():
    hits = rows(shot(170.0), shot(160.0, target=ENEMY, attacker=RECORDER), shot(165.0))
    assert [(hit.hit_index, hit.battle_time) for hit in hits] == [(1, 60.0), (2, 65.0),
                                                                  (0, 70.0)]


def test_no_time_before_the_battle_and_without_its_start():
    assert row(shot(90.0)).battle_time == 0.0
    assert row(shot(90.0), start_server_time=None).battle_time is None


def test_the_time_left_on_the_battle_timer():
    def left(server_time, **fields):
        return row(shot(server_time), **fields).time_left
    assert left(280.0, time_limit=900.0) == 720.0
    # Before the start and after the time ran out.
    assert left(90.0, time_limit=900.0) == 900.0
    assert left(1001.0, time_limit=900.0) == 0.0
    assert left(280.0) is None
    assert left(280.0, time_limit=900.0, start_server_time=None) is None


def test_the_result_of_a_hit_without_damage_by_its_last_point():
    def result(points):
        return row(shot(161.5, damage=0, points=points)).result

    assert result((point(effect=4), point(effect=2))) == RICOCHET
    assert result((point(effect=0), None)) == NO_DAMAGE
    assert result((point(effect=3),)) == BLOCKED
    assert result((None,)) == BLOCKED
    assert row(explosion(161.5, damage=0)).result == BLOCKED


def test_the_hit_that_destroyed_the_recorder_by_its_damage_info():
    for code in (8, 25, 26):
        assert row(shot(161.5), damage_info(161.5, code=code)).is_kill
    # A module destroyed, the vehicle not.
    assert not row(shot(161.5), damage_info(161.5, code=4)).is_kill


def test_the_hit_that_destroyed_an_enemy_by_the_shots_result():
    first, last = rows(
        shot(161.5, target=ENEMY, attacker=RECORDER), shot_result(161.5),
        shot(169.0, target=ENEMY, attacker=RECORDER), shot_result(169.0, flags=PIERCED | KILLED))
    assert (first.is_kill, last.is_kill) == (False, True)
    assert last.result == DAMAGE


def test_the_shells_heading_by_the_direction_of_the_hit():
    assert row(shot(161.5), direction(161.5)).hit_dir_yaw == -1.8


def test_the_crits_of_a_hit_on_the_recorder_by_its_direction():
    hit = row(shot(161.5), direction(161.5, crits=4097 | 1 << 24))
    assert (hit.crits, hit.has_crits) == (3, True)


def test_the_crits_of_a_hit_by_the_recorder_by_its_event():
    hit = row(shot(161.5, target=ENEMY, attacker=RECORDER),
              shot_result(161.5, flags=PIERCED | MODULE), event(162.0, CRIT, value=2))
    assert (hit.crits, hit.has_crits) == (2, True)


def test_the_crits_of_a_hit_by_the_recorder_without_their_number():
    hit = row(shot(161.5, target=ENEMY, attacker=RECORDER),
              shot_result(161.5, flags=PIERCED | MODULE))
    assert (hit.crits, hit.has_crits) == (None, True)


def test_the_shell_kind():
    assert row(explosion(161.5)).shell_kind == 'HIGH_EXPLOSIVE'
    assert row(shot(161.5, points=(None,))).shell_kind is None
    assert row(shot(161.5, points=(point(shell_type=HOLLOW_CHARGE),))).shell_kind == (
        'HOLLOW_CHARGE')


def test_premium_when_the_attackers_gun_has_one_shell_of_the_kind():
    assert row(shot(161.5, points=(point(shell_type=HOLLOW_CHARGE),))).is_gold_shell is True


def test_premium_of_a_hit_on_the_recorder_by_its_event():
    # From 150.0 the ally's vehicle has a standard and a premium armor piercing shell.
    def is_gold(shell_type):
        made = battle(shot(161.5, attacker=ALLY), event(
            161.6, RECEIVED_DAMAGE, target=ALLY, shell_type=shell_type, is_gold=1))
        made.vehicles.append(Vehicle(ALLY, 150.0, HEAVY, 1650))
        return hit_rows(made, ITEMS)[0].is_gold_shell

    assert is_gold(LOG_ARMOR_PIERCING) is True
    assert is_gold(LOG_HE_MODERN) is None


def test_premium_of_a_hit_by_the_recorder_by_its_shot():
    gold = ammo(160.0, 9, 1546)
    hits = rows(ammo(150.0, 10, 1546), gold, shot(161.5, target=ENEMY, attacker=RECORDER),
                shot(162.5, target=ENEMY, attacker=RECORDER, points=(None,)))
    assert [hit.is_gold_shell for hit in hits] == [True, True]


def test_premium_not_known():
    assert row(shot(161.5, target=ENEMY, attacker=RECORDER)).is_gold_shell is None
    assert row(explosion(161.5, target=ENEMY, attacker=RECORDER)).is_gold_shell is None


def test_the_shell_mode_by_the_event():
    def mode(mechanic_shot):
        return row(shot(161.5),
                   event(161.6, RECEIVED_DAMAGE, mechanic_shot=mechanic_shot)).shell_mode

    assert (mode(2), mode(1), mode(0)) == (CALIBRATED, STANDARD, None)


def test_the_shell_mode_by_the_switcher_without_an_event():
    def mode(**switcher):
        made = battle(shot(161.5))
        snapshot(made, 161.5, **switcher)
        return hit_rows(made, ITEMS)[0].shell_mode

    assert mode(last_calibrated_shot=161.2) == CALIBRATED
    assert mode(last_calibrated_shot=150.0) == STANDARD
    assert mode(has_switcher=False) is None
    assert mode(battle_player_id=ALLY) is None
    assert row(shot(161.5)).shell_mode is None


def test_the_vehicle_of_the_player_at_the_hit():
    made = battle(shot(90.0), shot(161.5))
    made.vehicles.append(Vehicle(ENEMY, 150.0, LIGHT, 1650))
    assert [hit.other_vehicle_type_cd for hit in hit_rows(made, ITEMS)] == [None, 1569]


def test_the_vehicle_hit_at_the_hit():
    made = battle(shot(90.0, target=ENEMY, attacker=RECORDER),
                  shot(161.5, target=ENEMY, attacker=RECORDER))
    made.vehicles.append(Vehicle(ENEMY, 150.0, LIGHT, 1650))
    assert [hit.target_vehicle_descriptor for hit in hit_rows(made, ITEMS)] == [None, LIGHT]


def test_the_friendly_fire():
    def friendly(**fields):
        return row(shot(161.5, **fields)).is_friendly_fire

    assert friendly(target=ALLY, attacker=RECORDER, damage=0) is True
    assert friendly(attacker=ALLY, damage=0) is True
    assert friendly(attacker=ALLY) is False
    assert friendly(damage=0) is False
    assert friendly(attacker=0, damage=0) is False


def test_an_explosion_event_of_any_shell_tells_premium():
    hit = row(explosion(161.5), event(161.6, RECEIVED_DAMAGE, value=60, shell_type=LOG_HE_MODERN,
                                      is_gold=1))
    assert hit.is_gold_shell is True


def test_the_attackers_vehicle_at_the_hit():
    made = battle(shot(90.0), shot(161.5))
    made.vehicles.append(Vehicle(ENEMY, 150.0, LIGHT, 1650))
    assert [hit.attacker_vehicle_descriptor for hit in hit_rows(made, ITEMS)] == [None, LIGHT]
