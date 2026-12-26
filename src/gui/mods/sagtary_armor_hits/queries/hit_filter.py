"""The filter of the hits list and the steps through the hits it shows.

The filter chooses the sides and the results: in each, all of them or some. A click on 'All'
('') chooses all of them; on an item while all are chosen, only that one; else it turns that one
over, and when none or all are left all of them are chosen. Each item has how many hits it has
under the other group's choice.
"""
from __future__ import absolute_import, division, print_function

from collections import namedtuple

from ..models.record import Record
from .hit_rows import RESULTS, SIDES

# The item of a group that chooses all of them.
ALL = ''


class HitFilter(Record, namedtuple('HitFilter', ('sides', 'results'))):
    """The sides (hit_rows.SIDES) and the results (hit_rows.RESULTS) the list shows, in their
    order."""

    __slots__ = ()


ALL_HITS = HitFilter(SIDES, RESULTS)


def pressed(chosen, item, items):
    """Return the items chosen after a click on the item (ALL for all of them)."""
    if item == ALL:
        return items
    if len(chosen) == len(items):
        return (item,)
    left = set(chosen) ^ {item}
    if not left or len(left) == len(items):
        return items
    return tuple(each for each in items if each in left)


def with_side(hit_filter, side):
    """Return the filter after a click on the side (ALL for all of them)."""
    return hit_filter._replace(sides=pressed(hit_filter.sides, side, SIDES))


def with_result(hit_filter, result):
    """Return the filter after a click on the result (ALL for all of them)."""
    return hit_filter._replace(results=pressed(hit_filter.results, result, RESULTS))


def visible_rows(rows, show_friendly_fire):
    """Return the rows (hit_rows.HitRow) without the friendly fire unless it is shown."""
    return [row for row in rows if show_friendly_fire or not row.is_friendly_fire]


def shown_rows(rows, hit_filter):
    """Return the rows that pass the filter, in their order."""
    return [row for row in rows
            if row.side in hit_filter.sides and row.result in hit_filter.results]


def side_counts(rows, hit_filter):
    """Return {side or ALL: how many of the rows have it} under the filter's results."""
    return _counts(rows, 'side', SIDES, HitFilter(SIDES, hit_filter.results))


def result_counts(rows, hit_filter):
    """Return {result or ALL: how many of the rows have it} under the filter's sides."""
    return _counts(rows, 'result', RESULTS, HitFilter(hit_filter.sides, RESULTS))


def _counts(rows, field, items, hit_filter):
    rows = shown_rows(rows, hit_filter)
    counts = {item: 0 for item in items}
    for row in rows:
        counts[getattr(row, field)] += 1
    counts[ALL] = len(rows)
    return counts


def stepped(keys, chosen, delta):
    """Return the key delta places after the chosen one among the keys, round the ends; from the
    first one when the chosen one is not among them. None without keys."""
    if not keys:
        return None
    position = keys.index(chosen) if chosen in keys else 0
    return keys[(position + delta) % len(keys)]
