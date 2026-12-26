"""What a hit by the recorder did to the modules and the crew of its target, as far as the client
is told.

Three records tell it. The flags of the shot's result name a track, a gun and a fire, and that
something was damaged. The CRIT event tells how many kinds of modules and crew roles were damaged,
not which ones. Neither tells whether a module is critical or destroyed. The health of the target
after the hit destroyed it tells that its ammo rack was destroyed.
"""
from __future__ import absolute_import, division, print_function

from collections import namedtuple

from ..models.record import Record
from .codes import (CHASSIS_DAMAGED, CRIT, FIRE_STARTED, GUN_DAMAGED, MODULE_DAMAGED,
                    event_value, is_ammo_bay_destroyed)
from .device_damage import CHASSIS

# The module kinds the flags name (the chassis: a track, a wheel of a wheeled vehicle) and the one
# the target's health names.
GUN = 'gun'
AMMO_BAY = 'ammoBay'
_NAMED_KINDS = ((CHASSIS_DAMAGED, CHASSIS), (GUN_DAMAGED, GUN))


class DealtCrits(Record, namedtuple('DealtCrits', ('count', 'kinds', 'others', 'is_fire'))):
    """The critical damage of a hit by the recorder.

    count: the kinds of modules and crew roles damaged, None when not known. kinds: those the
    client names: CHASSIS, GUN and AMMO_BAY, the last one always destroyed. others: how many more
    there are, modules or crew; None when there is something but not known how much; 0 also when
    it is not known whether there is more.
    is_fire: the hit set the target on fire, which count has not.
    """

    __slots__ = ()

    @property
    def has_any(self):
        """Whether the hit damaged a module or the crew."""
        return bool(self.count or self.kinds or self.others is None)


def dealt_crits(records):
    """Return the DealtCrits of a hit by the recorder by its records
    (queries.hit_matching.HitRecords)."""
    result = records.shot_result
    flags = 0 if result is None else result.hit_flags
    kinds = tuple(kind for flag, kind in _NAMED_KINDS if flags & flag)
    if records.death_health is not None and is_ammo_bay_destroyed(records.death_health):
        kinds += (AMMO_BAY,)
    is_damaged = bool(flags & MODULE_DAMAGED or kinds)
    events = [event for event in records.battle_events if event.event_type == CRIT]
    if events:
        count = _count(events[0])
    else:
        # The client is not told of 0: without the event nothing was damaged, unless the flags
        # tell otherwise.
        count = None if result is None or is_damaged else 0
    if count is not None:
        others = max(0, count - len(kinds))
    else:
        others = None if is_damaged and not kinds else 0
    return DealtCrits(count, kinds, others, bool(flags & FIRE_STARTED))


def _count(event):
    # An event of more hits has the sum of their crits, and each of its hits has one at least: as
    # many crits as hits is one each. Of more crits it is not known which hit has them.
    value = event_value(event)
    if value == event.count:
        return 1
    return value if event.count == 1 else None
