"""The list of battles the page shows."""
from __future__ import absolute_import, division, print_function

from collections import namedtuple

from ..models.battle import vehicle_type_cd
from ..models.record import Record


class BattleListItem(Record, namedtuple('BattleListItem', (
        'arena_unique_id', 'arena_type_id', 'vehicle_type_cds', 'started_at', 'team_result'))):
    """A battle in the list: the recorder's vehicle types (intCD) in the order it had them."""

    __slots__ = ()


def battle_list(battles):
    """Return the battles (the oldest first, as the repository has them) newest first."""
    return [_item(battle) for battle in reversed(battles)]


def _item(battle):
    recorder_id = battle.recorder.battle_player_id
    type_cds = []
    for vehicle in battle.vehicles:
        type_cd = vehicle_type_cd(vehicle.vehicle_descriptor)
        if vehicle.battle_player_id == recorder_id and type_cd not in type_cds:
            type_cds.append(type_cd)
    return BattleListItem(battle.arena_unique_id, battle.arena_type_id, tuple(type_cds),
                          battle.started_at, battle.team_result)
