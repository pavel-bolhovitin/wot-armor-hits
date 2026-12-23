"""What the panel of the chosen hit shows besides its row (HitRow.details): the players' names,
the distance, the damage to the modules and the crew."""
from __future__ import absolute_import, division, print_function

from collections import namedtuple
from math import sqrt

from ..models.record import Record
from .dealt_crits import dealt_crits
from .device_damage import device_damage


class HitDetails(Record, namedtuple('HitDetails', (
        'attacker_name', 'target_name', 'distance', 'device_damage', 'dealt_crits'))):
    """The details of a hit.

    attacker_name, target_name: of the players, None when not known. distance: meters between
    the attacker and the target at the hit, None when the client did not know the place of one of
    them. device_damage: queries.device_damage.DeviceDamage of a hit on the recorder, None of a
    hit by the recorder. dealt_crits: queries.dealt_crits.DealtCrits of a hit by the recorder,
    None of a hit on the recorder.
    """

    __slots__ = ()


def hit_details(battle, hit, records, target_descriptor, items):
    """Return the HitDetails of the battle's hit.

    records: the hit's queries.hit_matching.HitRecords. target_descriptor: the compact descriptor
    (hex) of the target's vehicle, None when not known. items: services.interfaces.VehicleItems.
    """
    names = {player.battle_player_id: player.name for player in battle.players}
    is_received = hit.target_battle_player_id == battle.recorder.battle_player_id
    damage = None
    if is_received and target_descriptor is not None:
        damage = device_damage(
            records, lambda extra_index: items.extra_name(target_descriptor, extra_index))
    return HitDetails(
        attacker_name=names.get(hit.attacker_battle_player_id),
        target_name=names.get(hit.target_battle_player_id),
        distance=_distance(battle, hit),
        device_damage=damage,
        dealt_crits=None if is_received else dealt_crits(records))


def _distance(battle, hit):
    # A vehicle known from the minimap only has no height: then along the ground.
    snapshot = battle.snapshots.at(hit.server_time)
    if snapshot is None:
        return None
    seen = {vehicle.battle_player_id: vehicle for vehicle in snapshot.vehicles}
    attacker = seen.get(hit.attacker_battle_player_id)
    target = seen.get(hit.target_battle_player_id)
    if attacker is None or target is None:
        return None
    height = 0.0
    if attacker.is_visible and target.is_visible:
        height = attacker.position_y - target.position_y
    return sqrt((attacker.position_x - target.position_x) ** 2 + height ** 2
                + (attacker.position_z - target.position_z) ** 2)
