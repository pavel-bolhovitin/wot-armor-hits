"""What a hit on the recorder did to the modules and the crew of its vehicle.

Two records tell it. The crits mask of the hit's direction tells the kinds: a gun, a track, a
loader. The damage infos tell which one of a kind, the left track or the second loader, but only
of a module whose state changed.
"""
from __future__ import absolute_import, division, print_function

from collections import namedtuple

from ..models.record import Record
from .codes import (CRITICAL, DAMAGE_INFO_STATES, DESTROYED, crits_mask_destroyed_devices,
                    crits_mask_devices, crits_mask_tankmen)

# The states of a module or a crew member, the worst one last; a hurt crew member is critical.
NORMAL = 'normal'
STATES = (NORMAL, CRITICAL, DESTROYED)
# The module kind of the tracks and the wheels, as the battle's damage panel has it.
CHASSIS = 'chassis'
_CHASSIS_KINDS = ('track', 'wheel')
_CHASSIS_EXTRAS = ('leftTrack', 'rightTrack', 'wheel')
# The end of the client's names of the modules' and the crew members' extras.
_EXTRA_SUFFIX = 'Health'


class DeviceDamage(Record, namedtuple('DeviceDamage', ('kinds', 'devices'))):
    """What a hit damaged, each at the worst state the hit left it in (STATES).

    kinds: ((name, state), ...) of the module kinds ('engine', 'chassis') and the crew's roles
    ('loader'). devices: ((name, state), ...) of the modules and the crew members told apart
    ('leftTrack0', 'wheel3', 'loader2').
    """

    __slots__ = ()


def device_damage(records, extra_name):
    """Return the DeviceDamage of a hit on the recorder by its records
    (queries.hit_matching.HitRecords).

    extra_name: gives the client's name of the vehicle's extra by its index
    (damage_infos[].extra_index).
    """
    kinds = {}
    if records.hit_direction is not None:
        mask = records.hit_direction.crits
        for names, state in ((crits_mask_devices(mask), CRITICAL),
                             (crits_mask_tankmen(mask), CRITICAL),
                             (crits_mask_destroyed_devices(mask), DESTROYED)):
            for name in names:
                _put(kinds, CHASSIS if name in _CHASSIS_KINDS else name, state)
    devices = {}
    for info in records.damage_infos:
        state = DAMAGE_INFO_STATES.get(info.damage_index)
        if state is None:
            continue
        name = extra_name(info.extra_index)
        if name.endswith(_EXTRA_SUFFIX):
            name = name[:-len(_EXTRA_SUFFIX)]
        # An info of a kind the mask does not have is of another shell of the moment.
        if device_kind(name) in kinds:
            _put(devices, name, state)
            _put(kinds, device_kind(name), state)
    return DeviceDamage(tuple(sorted(kinds.items())), tuple(sorted(devices.items())))


def device_kind(name):
    """Return the module kind or the role of a module or a crew member: 'chassis' of
    'leftTrack0', 'loader' of 'loader2'."""
    kind = name.rstrip('0123456789')
    return CHASSIS if kind in _CHASSIS_EXTRAS else kind


def _put(states, name, state):
    # The worst of the state and the one there.
    states[name] = max(states.get(name, NORMAL), state, key=STATES.index)
