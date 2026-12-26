"""Which records of the recorder's lists belong to which hit, by the rules of
docs/v2-hit-matching.md: hit_directions, damage_infos, shot_results, vehicle_ammo, battle_events,
in this order, then the vehicle_deaths of the hits that destroyed their targets.

Each list has its main rule and a fallback one with a wider window of time. The fallback goes
after the main one has gone over all records of the list: only for the records left without a
hit, only among the hits not taken.
"""
from __future__ import absolute_import, division, print_function

from collections import OrderedDict, namedtuple

from ..models.hits import EXPLOSION, SHOT
from ..models.record import Record
from .codes import (ATTACK_IS_EXTERNAL_EXPLOSION, CRIT, DAMAGE, HEALTH_DAMAGED, MODULE_DAMAGED,
                    MODULE_DAMAGED_HITS, RECEIVED_CRIT, RECEIVED_DAMAGE, RECEIVED_EVENTS,
                    SHOT_DAMAGE_INFO_CODES, TANKING, VEHICLE_KILLED, event_attack_reason,
                    event_value)

# The fallback rules: the nearest hit at most this far in seconds.
_FALLBACK_SECONDS = 1.5
# The windows of server_time of the record - server_time of the hit, in seconds: (lowest,
# highest).
_RESULT_WINDOW = (0.0, 6.0)
_SHOT_WINDOW = (0.0, 10.0)
_EVENT_WINDOW = (0.0, 6.0)
_EVENT_FALLBACK_WINDOW = (-1.5, 7.5)


class HitRecords(Record, namedtuple('HitRecords', (
        'hit_direction', 'damage_infos', 'shot_result', 'shot', 'battle_events',
        'death_health'))):
    """The records of a hit: its HitDirection, its DamageInfo records, its ShotResult, the
    VehicleAmmo record of its shot, its BattleEvent records (one of a type at most), the
    health of its target after the hit destroyed it. None or () without one."""

    __slots__ = ()


def match_hits(battle, items):
    """Return the records of each hit of the battle (HitRecords), in the order of battle.hits.

    items: services.interfaces.VehicleItems, for the shells of vehicle_ammo.
    """
    hits = list(battle.hits)
    recorder = battle.recorder.battle_player_id
    directions = list(battle.hit_directions)
    results = list(battle.shot_results)
    direction_of = _hit_directions(hits, directions, recorder)
    infos_of = _damage_infos(hits, list(battle.damage_infos), recorder)
    result_of = _shot_results(hits, results, recorder)
    shot_of = _shots(hits, list(battle.vehicle_ammo), recorder, items)
    events_of = _battle_events(
        hits, list(battle.battle_events), recorder,
        {index: directions[record] for index, record in direction_of.items()},
        {index: results[record] for index, record in result_of.items()})
    return [HitRecords(
        hit_direction=_record(directions, direction_of.get(index)),
        damage_infos=tuple(infos_of.get(index, ())),
        shot_result=_record(results, result_of.get(index)),
        shot=shot_of.get(index),
        battle_events=tuple(events_of.get(index, ())),
        death_health=_death_health(battle, hits[index], _record(results, result_of.get(index))))
            for index in range(len(hits))]


def _death_health(battle, hit, result):
    # Of a hit by the recorder that destroyed its target: the lowest health of the death's records,
    # else the one in the next snapshot that sees the target.
    if result is None or not result.hit_flags & VEHICLE_KILLED:
        return None
    target = hit.target_battle_player_id
    healths = [death.health for death in battle.vehicle_deaths
               if death.battle_player_id == target
               and abs(death.server_time - hit.server_time) <= _FALLBACK_SECONDS]
    if healths:
        return min(healths)
    for snapshot in battle.snapshots:
        if snapshot.server_time > hit.server_time:
            for vehicle in snapshot.vehicles:
                if vehicle.battle_player_id == target and vehicle.is_visible:
                    return None if vehicle.is_alive else vehicle.health
    return None


def _record(records, index):
    return None if index is None else records[index]


def _by_time(records):
    # The indexes of the records in the order of their server_time; the same time in their order.
    return sorted(range(len(records)), key=lambda index: records[index].server_time)


def _same_moment(hits, candidates, server_time):
    # The main rule of hit_directions and damage_infos: the first hit of the moment.
    for index in candidates:
        if hits[index].server_time == server_time:
            return index
    return None


def _nearest(hits, candidates, server_time):
    # The fallback rule: the nearest hit in time, the first of the nearest ones.
    near = [(abs(server_time - hits[index].server_time), index) for index in candidates
            if abs(server_time - hits[index].server_time) <= _FALLBACK_SECONDS]
    return min(near)[1] if near else None


def _pair(hits, records, order, candidates, takes):
    """Give the records (indexes in order) their hits, rule after rule (_same_moment,
    _nearest), each over the records left; return {hit index: [record index]}.

    candidates(record): the indexes of its hits. takes: a hit taken by a record is not given to
    another one.
    """
    paired = {}
    left = order
    for rule in (_same_moment, _nearest):
        still = []
        for index in left:
            record = records[index]
            free = [hit for hit in candidates(record) if not (takes and hit in paired)]
            hit = rule(hits, free, record.server_time)
            if hit is None:
                still.append(index)
            else:
                paired.setdefault(hit, []).append(index)
        left = still
    return paired


def _hit_directions(hits, directions, recorder):
    # {hit index: index of its direction}.
    def candidates(direction):
        return [index for index, hit in enumerate(hits)
                if hit.target_battle_player_id == recorder
                and hit.attacker_battle_player_id == direction.attacker_battle_player_id]

    order = [index for index in _by_time(directions)
             if directions[index].attack_reason_id == 0
             and directions[index].target_battle_player_id == recorder]
    paired = _pair(hits, directions, order, candidates, takes=True)
    return {hit: records[0] for hit, records in paired.items()}


def _damage_infos(hits, infos, recorder):
    # {hit index: [its damage infos]}: a hit is not taken, a shell damages several modules.
    def candidates(info):
        return [index for index, hit in enumerate(hits)
                if hit.target_battle_player_id == recorder
                and hit.attacker_battle_player_id == info.attacker_battle_player_id]

    order = [index for index in range(len(infos))
             if infos[index].damage_index in SHOT_DAMAGE_INFO_CODES
             and infos[index].battle_player_id == recorder]
    paired = _pair(hits, infos, order, candidates, takes=False)
    return {hit: [infos[index] for index in records] for hit, records in paired.items()}


def _is_explosion_result(result):
    return result.hit_flags & ATTACK_IS_EXTERNAL_EXPLOSION != 0


def _shot_results(hits, results, recorder):
    # {hit index: index of its result}. A batch: the results of one call on one target, those of
    # a splash apart; it takes as many of the target's hits.
    batches = OrderedDict()
    for index in _by_time(results):
        result = results[index]
        key = (result.server_time, result.target_battle_player_id, _is_explosion_result(result))
        batches.setdefault(key, []).append(index)
    result_of = {}
    hit_of = {}
    for is_fallback in (False, True):
        for (server_time, target, is_explosion), batch in batches.items():
            left = [index for index in batch if index not in hit_of]
            kind = EXPLOSION if is_explosion else SHOT
            candidates = [index for index, hit in enumerate(hits)
                          if index not in result_of
                          and hit.attacker_battle_player_id == recorder
                          and hit.target_battle_player_id == target and hit.kind == kind]
            if is_fallback:
                near = [index for index in candidates
                        if abs(server_time - hits[index].server_time) <= _FALLBACK_SECONDS]
                chosen = sorted(near, key=lambda index: abs(server_time - hits[index].server_time))
            else:
                low, high = _RESULT_WINDOW
                chosen = sorted((index for index in candidates
                                 if low <= server_time - hits[index].server_time <= high),
                                key=lambda index: hits[index].server_time)
            chosen = chosen[:len(left)]
            for record, hit in _given(hits, results, left[:len(chosen)], chosen).items():
                hit_of[record] = hit
                result_of[hit] = record
    return result_of


def _given(hits, results, records, chosen):
    """Give the hits of a batch to its records (as many) by the records' flags, step by step, the
    hits in time order; return {record index: hit index}."""
    ordered = sorted(chosen, key=lambda index: hits[index].server_time)
    free = list(ordered)
    given = {}

    def give(record, pool):
        for hit in pool:
            if hit in free:
                free.remove(hit)
                given[record] = hit
                return

    def left():
        return [record for record in records if record not in given]

    for record in records:
        if results[record].hit_flags & VEHICLE_KILLED:
            give(record, [hit for hit in reversed(ordered) if hits[hit].damage > 0])
    for record in left():
        signs = _result_signs(results[record])
        give(record, [hit for hit in ordered if _hit_signs(hits[hit]) == signs])
    for record in left():
        is_damaged, _ = _result_signs(results[record])
        give(record, [hit for hit in ordered if (hits[hit].damage > 0) == is_damaged])
    for record in left():
        give(record, free)
    return given


def _result_signs(result):
    # Whether the target lost health, whether a module was damaged.
    return bool(result.hit_flags & HEALTH_DAMAGED), bool(result.hit_flags & MODULE_DAMAGED)


def _hit_signs(hit):
    # The same of the hit; the points of an explosion are not told.
    effects = () if hit.kind == EXPLOSION else [
        point.hit_effect_code for point in hit.hit_points if point is not None]
    return hit.damage > 0, any(effect in MODULE_DAMAGED_HITS for effect in effects)


def shell_type(hit):
    """The shell kind of the hit (index of SHELL_TYPES_LIST) from its first decoded point; None
    for an explosion and a shot without decoded points."""
    if hit.kind == EXPLOSION:
        return None
    for point in hit.hit_points:
        if point is not None:
            return point.shell_type
    return None


def _shots(hits, ammo, recorder, items):
    # {hit index: the VehicleAmmo record of its shot}: a shot is a record with fewer shells than
    # the last one of the same shell. A shot is not taken: a splash hits several vehicles.
    shells = {}
    shots = []
    last = {}
    for record in ammo:
        if record.compact_descr not in shells:
            shells[record.compact_descr] = items.shell(record.compact_descr)
        previous = last.get(record.compact_descr)
        if (shells[record.compact_descr] is not None and previous is not None
                and record.quantity < previous.quantity):
            shots.append(record)
        last[record.compact_descr] = record
    shot_of = {}
    for index, hit in enumerate(hits):
        if hit.attacker_battle_player_id != recorder:
            continue
        kind = shell_type(hit)
        fits = [(number, shot) for number, shot in enumerate(shots)
                if kind is None or shells[shot.compact_descr].kind == kind]
        low, high = _SHOT_WINDOW
        main = [(shot.server_time, number, shot) for number, shot in fits
                if low <= hit.server_time - shot.server_time <= high]
        near = [(abs(hit.server_time - shot.server_time), number, shot) for number, shot in fits
                if abs(hit.server_time - shot.server_time) <= _FALLBACK_SECONDS]
        if main:
            shot_of[index] = max(main)[2]
        elif near:
            shot_of[index] = min(near)[2]
    return shot_of


def _event_hits(hits, event, recorder):
    # The hits of the event's pair of vehicles, the latest first.
    if event.event_type in RECEIVED_EVENTS:
        pair = (recorder, event.target_battle_player_id)
    else:
        pair = (event.target_battle_player_id, recorder)
    indexes = [index for index, hit in enumerate(hits)
               if (hit.target_battle_player_id, hit.attacker_battle_player_id) == pair]
    return sorted(indexes, key=lambda index: hits[index].server_time, reverse=True)


def _battle_events(hits, events, recorder, direction_of, result_of):
    # {hit index: [its battle events]}. The hits of an event: a set of event.count hits of the
    # pair whose values add up to the event's value, the latest set; a hit is taken by one event
    # of a type. Rule 3: TANKING by the count of the hits without damage.
    def value_of(event_type):
        if event_type in (RECEIVED_DAMAGE, DAMAGE):
            return lambda index: hits[index].damage
        if event_type == TANKING:
            return lambda index: (direction_of[index].damage
                                  if index in direction_of and direction_of[index].is_blocked
                                  else 0)
        if event_type == RECEIVED_CRIT:
            return lambda index: (bin(direction_of[index].crits).count('1')
                                  if index in direction_of else 0)
        return lambda index: (1 if index in result_of
                              and result_of[index].hit_flags & MODULE_DAMAGED else 0)

    def no_damage(index):
        return 1 if hits[index].damage == 0 else 0

    order = [index for index in _by_time(events)
             if events[index].event_type in (TANKING, CRIT, DAMAGE, RECEIVED_CRIT, RECEIVED_DAMAGE)
             and event_attack_reason(events[index]) == 0]
    taken = {}
    found = {}
    passes = ((False, _EVENT_WINDOW), (False, _EVENT_FALLBACK_WINDOW),
              (True, _EVENT_WINDOW), (True, _EVENT_FALLBACK_WINDOW))
    for by_count, (low, high) in passes:
        for index in order:
            event = events[index]
            if index in found or (by_count and event.event_type != TANKING):
                continue
            value = no_damage if by_count else value_of(event.event_type)
            busy = taken.setdefault(event.event_type, set())
            candidates = [hit for hit in _event_hits(hits, event, recorder)
                          if hit not in busy
                          and low <= event.server_time - hits[hit].server_time <= high
                          and value(hit)]
            if by_count or event.event_type == CRIT:
                need = event.count
            else:
                need = event_value(event)
            chosen = _latest_set(candidates, event.count, need, value)
            if chosen is not None:
                busy.update(chosen)
                found[index] = chosen
    events_of = {}
    for index in sorted(found, key=lambda index: events[index].server_time):
        for hit in found[index]:
            events_of.setdefault(hit, []).append(events[index])
    return events_of


def _latest_set(candidates, count, need, value):
    """Return count of the candidates (the latest first) whose values add up to need: the one
    with the latest hit, then the latest of the others, and so on; None without one."""
    failed = set()

    def search(start, left, rest):
        if left == 0:
            return [] if rest == 0 else None
        if (start, left, rest) in failed:
            return None
        for number in range(start, len(candidates) - left + 1):
            hit_value = value(candidates[number])
            if hit_value > rest:
                continue
            tail = search(number + 1, left - 1, rest - hit_value)
            if tail is not None:
                return [candidates[number]] + tail
        failed.add((start, left, rest))
        return None

    return search(0, count, need)
