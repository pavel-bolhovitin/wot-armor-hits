"""The filter of the hits list and the steps through it."""
from __future__ import absolute_import, division, print_function

import pytest
from sagtary_armor_hits_v2.queries.hit_filter import (ALL, ALL_HITS, HitFilter, pressed,
                                                      result_counts, shown_rows, side_counts,
                                                      stepped, visible_rows, with_result,
                                                      with_side)
from sagtary_armor_hits_v2.queries.hit_rows import (BLOCKED, DAMAGE, DEALT, NO_DAMAGE, RECEIVED,
                                                    RICOCHET, HitRow)

ITEMS = ('a', 'b', 'c')


def hit(hit_index, side, result, is_friendly_fire=False):
    return HitRow(hit_index, side, 1.0, None, result, False, 0, 0, False, None, None, None, 12,
                  'Enemy', None, None, None, None, is_friendly_fire, None, None, None)


ROWS = [hit(0, RECEIVED, DAMAGE), hit(1, DEALT, DAMAGE), hit(2, DEALT, BLOCKED),
        hit(3, RECEIVED, RICOCHET, is_friendly_fire=True)]


@pytest.mark.parametrize('chosen, item, after', [
    (ITEMS, ALL, ITEMS),
    (('a',), ALL, ITEMS),
    (ITEMS, 'b', ('b',)),
    (('b',), 'c', ('b', 'c')),
    (('c', 'a'), 'a', ('c',)),
    (('b',), 'b', ITEMS),
    (('a', 'c'), 'b', ITEMS),
])
def test_a_click_on_an_item(chosen, item, after):
    assert pressed(chosen, item, ITEMS) == after


def test_a_click_on_a_side_and_on_a_result():
    received = with_side(ALL_HITS, RECEIVED)
    assert received == HitFilter((RECEIVED,), ALL_HITS.results)
    assert with_result(received, BLOCKED) == HitFilter((RECEIVED,), (BLOCKED,))


def test_the_friendly_fire_only_when_shown():
    assert visible_rows(ROWS, False) == ROWS[:3]
    assert visible_rows(ROWS, True) == ROWS


def test_the_rows_the_filter_shows():
    assert shown_rows(ROWS, ALL_HITS) == ROWS
    assert shown_rows(ROWS, HitFilter((DEALT,), (DAMAGE, RICOCHET))) == [ROWS[1]]


def test_the_counts_of_a_group_under_the_others_choice():
    hit_filter = HitFilter((DEALT,), (DAMAGE, RICOCHET))
    assert side_counts(ROWS, hit_filter) == {ALL: 3, RECEIVED: 2, DEALT: 1}
    assert result_counts(ROWS, hit_filter) == {ALL: 2, DAMAGE: 1, BLOCKED: 1, RICOCHET: 0,
                                               NO_DAMAGE: 0}


def test_the_steps_round_the_ends():
    keys = [4, 7, 9]
    assert stepped(keys, 7, 1) == 9
    assert stepped(keys, 9, 1) == 4
    assert stepped(keys, 4, -1) == 9
    assert stepped(keys, 5, 1) == 7
    assert stepped([], None, 1) is None
