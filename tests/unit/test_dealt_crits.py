"""The critical damage of a hit by the recorder."""
from __future__ import absolute_import, division, print_function

from fakes import ENEMY, RECORDER, FakeVehicleItems
from records import (CRIT, FIRE, GUN, MODULE, PIERCED, TRACK, battle, event, shot, shot_result)
from sagtary_armor_hits_v2.queries.hit_rows import hit_rows


def crits(*records):
    """[(count, kinds, others, is_fire)] of the recorder's hits."""
    return [row.details.dealt_crits for row in hit_rows(battle(*records), FakeVehicleItems())]


def dealt(server_time, flags):
    """A hit by the recorder and its result."""
    return (shot(server_time, target=ENEMY, attacker=RECORDER),
            shot_result(server_time, flags=PIERCED | flags))


def two(first, second, value):
    """The crits of two hits with their flags, one event with the value for both."""
    return crits(*(dealt(161.5, first) + dealt(162.0, second)
                   + (event(163.0, CRIT, value=value, count=2),)))


def test_the_named_and_the_others():
    assert crits(*dealt(161.5, TRACK) + (event(162.0, CRIT, value=1),)) == [
        (1, ('chassis',), 0, False)]
    assert crits(*dealt(161.5, TRACK | GUN) + (event(162.0, CRIT, value=3),)) == [
        (3, ('chassis', 'gun'), 1, False)]
    assert crits(*dealt(161.5, MODULE) + (event(162.0, CRIT, value=2),)) == [(2, (), 2, False)]


def test_no_critical_damage():
    assert crits(*dealt(161.5, 0)) == [(0, (), 0, False)]
    assert not crits(*dealt(161.5, 0))[0].has_any


def test_a_fire_is_not_of_the_number():
    assert crits(*dealt(161.5, FIRE)) == [(0, (), 0, True)]
    assert not crits(*dealt(161.5, FIRE))[0].has_any
    assert crits(*dealt(161.5, MODULE | FIRE) + (event(162.0, CRIT, value=1),)) == [
        (1, (), 1, True)]


def test_the_number_not_told():
    assert crits(*dealt(161.5, TRACK)) == [(None, ('chassis',), 0, False)]
    assert crits(*dealt(161.5, MODULE)) == [(None, (), None, False)]
    # Without the shot's result nothing is known.
    assert crits(shot(161.5, target=ENEMY, attacker=RECORDER)) == [(None, (), 0, False)]


def test_an_event_of_two_hits_with_one_each():
    assert two(TRACK, MODULE, 2) == [(1, ('chassis',), 0, False), (1, (), 1, False)]


def test_an_event_of_two_hits_with_more():
    hits = two(TRACK, MODULE, 3)
    assert hits == [(None, ('chassis',), 0, False), (None, (), None, False)]
    assert [hit.has_any for hit in hits] == [True, True]
