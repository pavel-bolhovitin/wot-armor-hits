"""The rows of the hits list: what the page shows of each hit of a battle, in time order."""
from __future__ import absolute_import, division, print_function

from collections import namedtuple

from ..models.battle import vehicle_type_cd
from ..models.hits import SHOT
from ..models.record import Record
from .codes import (HIGH_EXPLOSIVE, LOG_SHELL_TYPES, PIERCED_HITS, RECEIVED_EVENTS, RICOCHETS,
                    SHELL_KINDS, SHELL_SWITCHER_CHARGED, SHELL_SWITCHER_NOT_CHARGED,
                    SHOT_DEATH_INFO_CODES, VEHICLE_KILLED, event_mechanic_shot,
                    event_shell_is_gold, event_shell_type)
from .hit_details import hit_details
from .hit_matching import match_hits, shell_type
from .hit_scene import hit_scene

# The side of a hit: on the recorder, by the recorder.
RECEIVED = 'received'
DEALT = 'dealt'
SIDES = (RECEIVED, DEALT)

# The result of a hit: damage, else what the last point of the shell tells (the results of the
# client's armor tooltip): the armor stopped it, it ricocheted, it pierced the armor without
# damage.
DAMAGE = 'damage'
BLOCKED = 'blocked'
RICOCHET = 'ricochet'
NO_DAMAGE = 'no_damage'
RESULTS = (DAMAGE, BLOCKED, RICOCHET, NO_DAMAGE)

# The shell's mode of a gun with the shell params switcher.
STANDARD = 'standard'
CALIBRATED = 'calibrated'
_EVENT_SHELL_MODES = {SHELL_SWITCHER_NOT_CHARGED: STANDARD, SHELL_SWITCHER_CHARGED: CALIBRATED}
# A shot is calibrated when the switcher's last calibrated shot is at most this far from the hit,
# in seconds.
_CALIBRATED_SHOT_SECONDS = 1.0
# The event's shell types of any shell, for a hit without its shell kind.
_ANY_LOG_SHELL_TYPE = tuple(sorted(set(sum(LOG_SHELL_TYPES.values(), ()))))


class HitRow(Record, namedtuple('HitRow', (
        'hit_index', 'side', 'battle_time', 'time_left', 'result', 'is_kill', 'damage', 'crits',
        'has_crits', 'shell_kind', 'is_gold_shell', 'shell_mode', 'other_battle_player_id',
        'other_name', 'other_vehicle_type_cd', 'attacker_vehicle_type_cd',
        'attacker_vehicle_descriptor', 'target_vehicle_descriptor', 'is_friendly_fire',
        'hit_dir_yaw', 'scene', 'details'))):
    """A hit as the page shows it: a row of the list, its vehicle in the hangar.

    hit_index: its index in battle.hits. battle_time: seconds since the battle began, None when
    the start is not known. time_left: seconds left on the battle timer, None when the start or
    the battle's time limit is not known. is_kill: whether it destroyed its target. crits: how many
    modules and crew it damaged, None when not known. has_crits: whether it damaged some, also
    when not known how many.
    shell_kind: a name of SHELL_TYPES_LIST, None when not known. is_gold_shell: None when not
    known. shell_mode: STANDARD, CALIBRATED or None. other: the player that is not the recorder,
    its vehicle type (intCD) None when not known. attacker_vehicle_descriptor,
    target_vehicle_descriptor: the compact descriptor (hex) of the attacker's vehicle and of the
    vehicle hit, None when not known. is_friendly_fire: a hit of a player on its own team without
    damage. hit_dir_yaw: radians of the shell's heading in the world, from the hit indicator of a
    hit on the recorder; None without one. scene: what the 3D scene shows of it
    (queries.hit_scene.HitScene). details: what the panel of the hit shows besides
    (queries.hit_details.HitDetails).
    """

    __slots__ = ()


def hit_rows(battle, items):
    """Return the rows of the battle's hits (HitRow), in time order.

    items: services.interfaces.VehicleItems.
    """
    recorder = battle.recorder.battle_player_id
    teams = {player.battle_player_id: player.team for player in battle.players}
    names = {player.battle_player_id: player.name for player in battle.players}
    vehicles = list(battle.vehicles)
    rows = []
    for index, (hit, records) in enumerate(zip(battle.hits, match_hits(battle, items))):
        side = RECEIVED if hit.target_battle_player_id == recorder else DEALT
        attacker = hit.attacker_battle_player_id
        other = attacker if side == RECEIVED else hit.target_battle_player_id
        attacker_vehicle = _vehicle(vehicles, attacker, hit.server_time)
        other_vehicle = _vehicle(vehicles, other, hit.server_time)
        target_vehicle = _vehicle(vehicles, hit.target_battle_player_id, hit.server_time)
        attacker_team = teams.get(attacker)
        details = hit_details(battle, hit, records, _descriptor(target_vehicle), items)
        dealt = details.dealt_crits
        crits = _received_crits(records) if dealt is None else dealt.count
        rows.append(HitRow(
            hit_index=index,
            side=side,
            battle_time=_battle_time(battle, hit),
            time_left=_time_left(battle, hit),
            result=_result(hit),
            is_kill=_is_kill(side, records),
            damage=hit.damage,
            crits=crits,
            has_crits=bool(crits) if dealt is None else dealt.has_any,
            shell_kind=_shell_kind(hit),
            is_gold_shell=_is_gold_shell(hit, side, records, attacker_vehicle, items),
            shell_mode=_shell_mode(battle, hit, records),
            other_battle_player_id=other,
            other_name=names.get(other),
            other_vehicle_type_cd=_type_cd(other_vehicle),
            attacker_vehicle_type_cd=_type_cd(attacker_vehicle),
            attacker_vehicle_descriptor=_descriptor(attacker_vehicle),
            target_vehicle_descriptor=_descriptor(target_vehicle),
            is_friendly_fire=(attacker_team is not None and hit.damage == 0
                              and attacker_team == teams.get(hit.target_battle_player_id)),
            hit_dir_yaw=(None if records.hit_direction is None
                         else records.hit_direction.hit_dir_yaw),
            scene=hit_scene(battle, hit, () if attacker_vehicle is None else items.gun_shells(
                attacker_vehicle.vehicle_descriptor)),
            details=details))
    times = [hit.server_time for hit in battle.hits]
    return sorted(rows, key=lambda row: times[row.hit_index])


def _vehicle(vehicles, battle_player_id, server_time):
    # The player's vehicle at the moment: its last one seen by then; None when not known.
    found = None
    for vehicle in vehicles:
        if vehicle.battle_player_id == battle_player_id and vehicle.server_time <= server_time:
            found = vehicle
    return found


def _type_cd(vehicle):
    return None if vehicle is None else vehicle_type_cd(vehicle.vehicle_descriptor)


def _descriptor(vehicle):
    return None if vehicle is None else vehicle.vehicle_descriptor


def _battle_time(battle, hit):
    if battle.start_server_time is None:
        return None
    return max(0.0, hit.server_time - battle.start_server_time)


def _time_left(battle, hit):
    if battle.start_server_time is None or battle.time_limit is None:
        return None
    left = battle.start_server_time + battle.time_limit - hit.server_time
    return min(battle.time_limit, max(0.0, left))


def _points(hit):
    # The points the client decoded.
    return [] if hit.kind != SHOT else [point for point in hit.hit_points if point is not None]


def _result(hit):
    if hit.damage > 0:
        return DAMAGE
    points = _points(hit)
    if not points:
        return BLOCKED
    effect = points[-1].hit_effect_code
    if effect in RICOCHETS:
        return RICOCHET
    if effect in PIERCED_HITS:
        return NO_DAMAGE
    return BLOCKED


def _is_kill(side, records):
    # A hit on the recorder by the damage info of its death, a hit by the recorder by the flags of
    # the shot's result.
    if side == RECEIVED:
        return any(info.damage_index in SHOT_DEATH_INFO_CODES for info in records.damage_infos)
    return (records.shot_result is not None
            and records.shot_result.hit_flags & VEHICLE_KILLED != 0)


def _received_crits(records):
    # The bits of the crits mask of the hit's direction.
    if records.hit_direction is None:
        return None
    return bin(records.hit_direction.crits).count('1')


def _shell_kind(hit):
    # A high explosive shell's burst has no points: its kind is high explosive.
    kind = shell_type(hit) if hit.kind == SHOT else HIGH_EXPLOSIVE
    return None if kind is None else SHELL_KINDS[kind]


def _is_gold_shell(hit, side, records, attacker_vehicle, items):
    # The first rule that knows: the attacker's gun has one shell of the kind; the event of a hit
    # on the recorder; the shot of the recorder's hit.
    kind = shell_type(hit)
    if attacker_vehicle is not None and kind is not None:
        shells = [shell for shell in items.gun_shells(attacker_vehicle.vehicle_descriptor)
                  if shell.kind == kind]
        if len(shells) == 1:
            return shells[0].is_gold
    if side == RECEIVED:
        log_types = _ANY_LOG_SHELL_TYPE if kind is None else LOG_SHELL_TYPES[kind]
        for event in records.battle_events:
            if event.event_type in RECEIVED_EVENTS and event_shell_type(event) in log_types:
                return event_shell_is_gold(event) == 1
    elif records.shot is not None:
        return items.shell(records.shot.compact_descr).is_gold
    return None


def _shell_mode(battle, hit, records):
    # The event of the hit; without one, the attacker's shell params switcher at the hit.
    if records.battle_events:
        for event in records.battle_events:
            mode = _EVENT_SHELL_MODES.get(event_mechanic_shot(event))
            if mode is not None:
                return mode
        return None
    snapshot = battle.snapshots.at(hit.server_time)
    if snapshot is None:
        return None
    for vehicle in snapshot.vehicles:
        if vehicle.battle_player_id == hit.attacker_battle_player_id:
            switcher = vehicle.shell_params_switcher
            if switcher is None:
                return None
            last_shot = switcher.public_status.last_active_shot_timestamp
            if abs(hit.server_time - last_shot) <= _CALIBRATED_SHOT_SECONDS:
                return CALIBRATED
            return STANDARD
    return None
