"""The records of each hit, by the rules of docs/v2-hit-matching.md."""
from __future__ import absolute_import, division, print_function

from fakes import ALLY, ENEMY, RECORDER, FakeVehicleItems
from records import (BLOCKED_FLAGS, CRIT, DAMAGE, FIRE, HIGH_EXPLOSIVE, KILLED, MODULE, PIERCED,
                     RECEIVED_CRIT, RECEIVED_DAMAGE, SPLASH, TANKING, TRACK, ammo, battle,
                     damage_info, death, direction, event, explosion, point, shot, shot_result,
                     snapshot)
from sagtary_armor_hits_v2.queries.hit_matching import match_hits, shell_type


def matched(*records):
    return match_hits(battle(*records), FakeVehicleItems())


def directions(*records):
    return [hit.hit_direction for hit in matched(*records)]


def test_a_direction_takes_the_hit_of_its_moment_from_its_attacker():
    hit_direction = direction(301.5)
    assert directions(shot(301.5, attacker=ALLY), shot(301.5), hit_direction) == [
        None, hit_direction]


def test_directions_of_one_moment_take_its_hits_in_order():
    first, second = direction(301.5, damage=23), direction(301.5, damage=20)
    assert directions(shot(301.5), shot(301.5), second, first) == [second, first]


def test_a_direction_not_of_a_shell_has_no_hit():
    assert directions(shot(301.5), direction(301.5, reason=2)) == [None]


def test_a_direction_without_a_hit_of_its_moment_takes_the_nearest():
    late = direction(302.0)
    assert directions(shot(301.0), shot(301.9), late, direction(310.0)) == [None, late]


def test_a_hit_has_the_damage_infos_of_a_shell_at_its_moment():
    destroyed, crew, near = damage_info(301.5), damage_info(301.5, code=7), damage_info(306.1)
    hits = matched(shot(301.5), shot(305.0), destroyed, crew, damage_info(301.5, code=9), near,
                   damage_info(320.0))
    assert [hit.damage_infos for hit in hits] == [(destroyed, crew), (near,)]


def results(*records):
    return [hit.shot_result for hit in matched(*records)]


def test_a_batch_of_results_takes_as_many_hits_on_its_target():
    blocked, pierced = shot_result(302.4, flags=BLOCKED_FLAGS), shot_result(302.4)
    hits = (shot(301.0, target=ENEMY, attacker=RECORDER),
            shot(301.1, target=ENEMY, attacker=RECORDER, damage=0),
            shot(301.2, target=ALLY, attacker=RECORDER))
    assert results(*hits + (pierced, blocked)) == [pierced, blocked, None]


def test_a_result_of_a_pierced_module_without_damage_takes_the_ricochet():
    # The track behind the ricochet is pierced (256), the hull is not (32).
    ricochet = shot_result(302.4, flags=1048576 | 256 | 32)
    burning = shot_result(302.4, flags=PIERCED | TRACK | FIRE)
    hits = (shot(301.7, target=ENEMY, attacker=RECORDER, damage=0, points=(point(effect=2),)),
            shot(302.4, target=ENEMY, attacker=RECORDER, points=(point(effect=6),)))
    assert results(*hits + (ricochet, burning)) == [ricochet, burning]
    assert results(*hits + (burning, ricochet)) == [ricochet, burning]


def test_a_result_of_a_damaged_module_takes_the_hit_with_its_effect():
    plain, module = shot_result(302.4), shot_result(302.4, flags=PIERCED | MODULE)
    hits = (shot(301.0, target=ENEMY, attacker=RECORDER, points=(point(effect=6), None)),
            shot(301.1, target=ENEMY, attacker=RECORDER))
    assert results(*hits + (plain, module)) == [module, plain]


def test_the_killing_result_takes_the_last_hit_with_damage():
    killing, other = shot_result(302.4, flags=PIERCED | KILLED), shot_result(302.4)
    hits = (shot(301.0, target=ENEMY, attacker=RECORDER),
            shot(301.1, target=ENEMY, attacker=RECORDER),
            shot(301.2, target=ENEMY, attacker=RECORDER, damage=0))
    assert results(*hits + (killing, other)) == [other, killing, None]


def test_a_result_without_damage_takes_a_hit_with_damage_when_none_is_left():
    blocked = shot_result(302.4, flags=BLOCKED_FLAGS)
    assert results(shot(301.0, target=ENEMY, attacker=RECORDER), blocked) == [blocked]


def test_killing_results_take_the_last_hits_with_damage():
    first = shot_result(302.4, flags=SPLASH | KILLED)
    second = shot_result(302.4, flags=SPLASH | KILLED | MODULE)
    hits = (explosion(301.0, target=ENEMY, attacker=RECORDER),
            explosion(301.1, target=ENEMY, attacker=RECORDER))
    assert results(*hits + (first, second)) == [second, first]


def test_a_result_with_damage_takes_a_hit_without_damage_when_none_is_left():
    pierced = shot_result(302.4)
    assert results(shot(301.0, target=ENEMY, attacker=RECORDER, damage=0), pierced) == [pierced]


def test_a_splash_result_takes_a_splash_hit():
    splash, direct = shot_result(302.4, flags=SPLASH), shot_result(302.4)
    hits = (explosion(301.0, target=ENEMY, attacker=RECORDER),
            shot(301.1, target=ENEMY, attacker=RECORDER))
    assert results(*hits + (direct, splash)) == [splash, direct]


def test_results_without_hits_in_the_window_take_the_nearest():
    early = shot_result(300.0)
    assert results(shot(301.0, target=ENEMY, attacker=RECORDER), early,
                   shot_result(300.0), shot_result(290.0)) == [early]


def shots(*records):
    return [hit.shot for hit in matched(*records)]


def test_a_hit_has_the_last_shot_of_its_shell_before_it():
    shell = ammo(300.0, 28)
    records = (ammo(290.0, 30), ammo(295.0, 29), shell, ammo(299.0, 10, 1034),
               ammo(300.5, 9, 1034), shot(301.0, target=ENEMY, attacker=RECORDER), shot(302.0))
    assert shots(*records) == [shell, None]


def test_a_consumable_used_is_not_a_shot():
    records = (ammo(290.0, 1, 251), ammo(300.0, 0, 251),
               explosion(301.0, target=ENEMY, attacker=RECORDER))
    assert shots(*records) == [None]


def test_an_explosion_has_the_last_shot_of_any_shell():
    shell = ammo(300.0, 9, 1034)
    records = (ammo(290.0, 30), ammo(295.0, 29), ammo(290.0, 10, 1034), shell,
               explosion(301.0, target=ENEMY, attacker=RECORDER))
    assert shots(*records) == [shell]


def test_a_hit_without_a_shot_before_it_has_the_nearest_after_it():
    late = ammo(301.4, 29)
    records = (ammo(290.0, 30), late, shot(301.0, target=ENEMY, attacker=RECORDER),
               shot(320.0, target=ENEMY, attacker=RECORDER,
                    points=(None, point(shell_type=HIGH_EXPLOSIVE))))
    assert shots(*records) == [late, None]


def events_of(*records):
    return [hit.battle_events for hit in matched(*records)]


def test_an_event_takes_the_hits_whose_damage_adds_up_to_its_own():
    received = event(301.6, RECEIVED_DAMAGE, value=240)
    dealt = event(303.0, DAMAGE, value=300, count=2)
    mine = [shot(302.0 + number / 10, target=ENEMY, attacker=RECORDER, damage=damage)
            for number, damage in enumerate((150, 200, 250, 100))]
    records = [shot(301.5), shot(301.6, attacker=ALLY)] + mine + [received, dealt]
    assert events_of(*records) == [(received,), (), (), (dealt,), (), (dealt,)]


def test_an_event_of_several_hits_takes_the_latest_set():
    dealt = event(303.0, DAMAGE, value=200, count=2)
    records = tuple(shot(301.0 + number / 10, target=ENEMY, attacker=RECORDER, damage=100)
                    for number in range(3)) + (dealt,)
    assert events_of(*records) == [(), (dealt,), (dealt,)]


def test_an_event_without_a_set_has_no_hits():
    records = tuple(shot(301.0 + number / 10, target=ENEMY, attacker=RECORDER, damage=1)
                    for number in range(4)) + (event(303.0, DAMAGE, value=100, count=3),
                                               event(303.0, DAMAGE, value=2, count=1))
    assert events_of(*records) == [()] * 4


def test_an_event_not_of_a_shell_has_no_hits():
    assert events_of(shot(301.5), event(301.6, RECEIVED_DAMAGE, attack_reason=1)) == [()]


def test_an_event_takes_hits_a_little_after_it_by_the_fallback():
    received = event(301.0, RECEIVED_DAMAGE)
    assert events_of(shot(301.5), received) == [(received,)]


def test_tanking_takes_the_hits_blocked_by_their_directions():
    tanking = event(302.0, TANKING, value=300)
    records = (shot(301.0, damage=0), direction(301.0, damage=300, is_blocked=1),
               shot(301.5, damage=0), direction(301.5, damage=200, is_blocked=0), tanking)
    assert events_of(*records) == [(tanking,), ()]


def test_tanking_without_a_set_takes_the_latest_hits_without_damage():
    tanking = event(302.0, TANKING, value=300)
    records = (shot(301.0, damage=0), shot(301.5, damage=0), shot(301.7), tanking)
    assert events_of(*records) == [(), (tanking,), ()]


def test_tanking_by_count_in_the_wider_window():
    tanking = event(301.0, TANKING, value=300)
    assert events_of(shot(301.5, damage=0), tanking) == [(tanking,)]


def test_received_crits_take_the_hit_with_as_many_crits():
    crits = event(302.0, RECEIVED_CRIT, value=2)
    records = (shot(301.0), direction(301.0, crits=1), shot(301.5), direction(301.5, crits=4097),
               shot(301.7), crits)
    assert events_of(*records) == [(), (crits,), ()]


def test_crits_take_the_hits_with_a_module_damaged():
    crits = event(303.0, CRIT, value=3)
    records = (shot(301.0, target=ENEMY, attacker=RECORDER),
               shot(302.0, target=ENEMY, attacker=RECORDER), shot_result(301.0),
               shot_result(302.0, flags=PIERCED | MODULE), crits)
    assert events_of(*records) == [(), (crits,)]


def test_a_hit_has_its_events_of_each_type_in_time_order():
    damage, crits = event(302.0, RECEIVED_DAMAGE), event(301.9, RECEIVED_CRIT, value=1)
    records = (shot(301.5), direction(301.5, crits=1), damage, crits)
    assert events_of(*records) == [(crits, damage)]


def test_the_shell_kind_of_a_hit():
    assert shell_type(shot(1.0, points=(None, point(shell_type=HIGH_EXPLOSIVE)))) == 1
    assert shell_type(shot(1.0, points=(None,))) is None
    assert shell_type(explosion(1.0)) is None


def death_health(flags, *deaths, **later):
    """The death_health of a hit at 301.0; later: {health of the target in a snapshot: time}."""
    made = battle(shot(301.0, target=ENEMY, attacker=RECORDER),
                  shot_result(301.0, flags=PIERCED | flags), *deaths)
    snapshot(made, 301.0)
    for player_id, time, health in later.get('snapshots', ()):
        snapshot(made, time, battle_player_id=player_id, health=health)
    hit, = match_hits(made, FakeVehicleItems())
    return hit.death_health


def test_a_killing_hit_has_the_health_of_its_target_after_it():
    assert death_health(KILLED, death(301.1, 0), death(301.2, -13)) == -13
    assert death_health(KILLED, death(301.1, -13, target=ALLY)) is None
    assert death_health(KILLED, death(303.0, -13)) is None
    assert death_health(0, death(301.1, -13)) is None


def test_a_killing_hit_without_a_death_has_the_health_of_the_next_snapshot():
    assert death_health(KILLED, snapshots=[(ALLY, 302.0, 900), (ENEMY, 303.0, -29)]) == -29
    # The player came back to the battle: a later death is not of this hit.
    assert death_health(KILLED, snapshots=[(ENEMY, 302.0, 900), (ENEMY, 303.0, -29)]) is None
