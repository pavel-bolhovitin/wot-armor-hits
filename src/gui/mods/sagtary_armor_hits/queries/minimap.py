"""The minimap of a hit: where the players were, in the order they are drawn, and the line of its
shot."""
from __future__ import absolute_import, division, print_function

from collections import Counter, namedtuple
from math import cos, pi, sin

from ..models.battle import vehicle_type_cd
from ..models.record import Record

# Whose a vehicle is to the recorder.
RECORDER = 'recorder'
SQUADMAN = 'squadman'
ENEMY = 'enemy'
ALLY = 'ally'

# The layers from the top one: the recorder, the other player of the hit, the squadmen, the
# enemies by their class, the allies by their class; the vehicles of an unknown class under all.
_CLASSES = ('lightTank', 'AT-SPG', 'mediumTank', 'SPG', 'heavyTank')
_HIT_PLAYER = 'hit_player'
_LAYERS = ((RECORDER, _HIT_PLAYER, SQUADMAN)
           + tuple((side, class_tag) for side in (ENEMY, ALLY) for class_tag in _CLASSES))


class MinimapVehicle(Record, namedtuple('MinimapVehicle', (
        'x', 'y', 'side', 'vehicle_type_cd', 'class_tag', 'hull_yaw', 'gun_yaw',
        'health_part'))):
    """A vehicle on the map's picture.

    x, y: its place, 0 to 1 of the picture's side from the top left. side: RECORDER, SQUADMAN,
    ENEMY or ALLY. vehicle_type_cd, class_tag: the vehicle type (intCD) and its class, None when
    not known. hull_yaw, gun_yaw: radians the hull and the gun are turned to on the map, clockwise
    from up; None when the client did not see the vehicle. health_part: its health after the hit,
    0 to 1 of its largest; None when the client did not know one of the two.
    """

    __slots__ = ()


class ShotLine(Record, namedtuple('ShotLine', ('start', 'end', 'is_ray'))):
    """The line of a shot on the map's picture, between the attacker and the target.

    start, end: (x, y), 0 to 1 of the picture's side from the top left. is_ray: the client knew
    of one of the two only: the line goes from it to the edge of the picture.
    """

    __slots__ = ()


class Minimap(Record, namedtuple('Minimap', ('vehicles', 'shot_line'))):
    """What the minimap shows of a hit.

    vehicles: those the client knew of (MinimapVehicle), the lowest layer first: each one is
    drawn over those before it. shot_line: ShotLine, None when its way is not known.
    """

    __slots__ = ()


def hit_minimap(battle, hit_index, hit_dir_yaw, bounding_box, vehicle_class):
    """Return the Minimap of the battle's hit, from the snapshot of its moment.

    hit_index: the hit's place in battle.hits. hit_dir_yaw: radians of the shell's heading
    in the world, None when not known. bounding_box: ((min x, min z), (max x, max z)) of the map's
    picture in the world. vehicle_class: the class tag of a vehicle type (intCD).
    """
    hit = battle.hits[hit_index]
    snapshot = battle.snapshots.at(hit.server_time)
    if snapshot is None:
        return Minimap((), None)
    return Minimap(
        vehicles=tuple(_vehicles(
            battle, hit, _damage_taken(battle.hits, hit_index), snapshot, bounding_box,
            vehicle_class)),
        shot_line=_shot_line(hit, hit_dir_yaw, snapshot, bounding_box))


def _damage_taken(hits, hit_index):
    # {battle_player_id: damage} of the hit and of those before it at its moment. The snapshot's
    # health is before all of them: the client gets the new health after the hits, and shells that
    # hit together share one snapshot.
    server_time = hits[hit_index].server_time
    damage = Counter()
    while hit_index >= 0 and hits[hit_index].server_time == server_time:
        hit = hits[hit_index]
        damage[hit.target_battle_player_id] += hit.damage
        hit_index -= 1
    return damage


def _vehicles(battle, hit, damage_taken, snapshot, bounding_box, vehicle_class):
    # The lowest layer first. A destroyed vehicle is left out but the two of the hit: the hit can
    # be the one that destroyed it. Another hit of the moment can have destroyed one too, still
    # alive in the snapshot.
    recorder = battle.recorder
    players = {player.battle_player_id: player for player in battle.players}
    known = _known_vehicles(battle, hit.server_time)
    hit_players = (hit.attacker_battle_player_id, hit.target_battle_player_id)
    layered = []
    for seen in snapshot.vehicles:
        player_id = seen.battle_player_id
        vehicle = known.get(player_id)
        health_part = _health_part(seen, damage_taken[player_id], vehicle)
        is_destroyed = not seen.is_alive or health_part == 0
        if is_destroyed and player_id not in hit_players:
            continue
        x, y = _place(seen, bounding_box)
        side = _side(players[player_id], recorder)
        type_cd = None if vehicle is None else vehicle_type_cd(vehicle.vehicle_descriptor)
        class_tag = None if type_cd is None else vehicle_class(type_cd)
        layered.append((_layer(side, class_tag, player_id in hit_players), MinimapVehicle(
            x=x, y=y, side=side, vehicle_type_cd=type_cd, class_tag=class_tag,
            hull_yaw=seen.rotation_y, gun_yaw=_gun_yaw(seen),
            health_part=health_part)))
    layered.sort(key=lambda item: item[0], reverse=True)
    return [shown for _, shown in layered]


def _shot_line(hit, hit_dir_yaw, snapshot, bounding_box):
    # Straight between the two vehicles of the hit. Without the attacker a ray back from the
    # target against the shell's heading, without the target from the attacker along its gun.
    # None for a hit of a player on itself.
    if hit.attacker_battle_player_id == hit.target_battle_player_id:
        return None
    seen = {vehicle.battle_player_id: vehicle for vehicle in snapshot.vehicles}
    attacker = seen.get(hit.attacker_battle_player_id)
    target = seen.get(hit.target_battle_player_id)
    if attacker is not None and target is not None:
        return ShotLine(_place(attacker, bounding_box), _place(target, bounding_box), False)
    if target is not None:
        known, yaw = target, None if hit_dir_yaw is None else hit_dir_yaw + pi
    elif attacker is not None:
        known, yaw = attacker, _gun_yaw(attacker)
    else:
        return None
    if yaw is None:
        return None
    start = _place(known, bounding_box)
    return ShotLine(start, _edge(start, yaw, bounding_box), True)


def _place(seen, bounding_box):
    # (x, y) of the vehicle of a snapshot on the map's picture.
    (min_x, min_z), (max_x, max_z) = bounding_box
    return ((seen.position_x - min_x) / (max_x - min_x),
            (max_z - seen.position_z) / (max_z - min_z))


def _gun_yaw(seen):
    if seen.turret_rotation_y is None:
        return None
    return seen.rotation_y + seen.turret_rotation_y


def _edge(start, yaw, bounding_box):
    # Where the way from the start by the heading in the world leaves the map's picture.
    (min_x, min_z), (max_x, max_z) = bounding_box
    steps = (sin(yaw) / (max_x - min_x), -cos(yaw) / (max_z - min_z))
    length = min(((1.0 if step > 0 else 0.0) - place) / step
                 for place, step in zip(start, steps) if step)
    return tuple(place + step * length for place, step in zip(start, steps))


def _health_part(seen, damage, vehicle):
    # What the damage left of the health of the vehicle of a snapshot, by the largest one of its
    # models.battle.Vehicle.
    if seen.health is None or vehicle is None or not vehicle.max_health:
        return None
    return min(1.0, max(0.0, (seen.health - damage) / vehicle.max_health))


def _known_vehicles(battle, server_time):
    # {battle_player_id: models.battle.Vehicle} known by the moment, each player's last one.
    return {vehicle.battle_player_id: vehicle
            for vehicle in battle.vehicles if vehicle.server_time <= server_time}


def _side(player, recorder):
    if player.battle_player_id == recorder.battle_player_id:
        return RECORDER
    if player.team != recorder.team:
        return ENEMY
    return SQUADMAN if player.platoon and player.platoon == recorder.platoon else ALLY


def _layer(side, class_tag, is_hit_player):
    # The index of the vehicle's layer, 0 on top.
    if side == RECORDER:
        return _LAYERS.index(RECORDER)
    if is_hit_player:
        return _LAYERS.index(_HIT_PLAYER)
    if side == SQUADMAN:
        return _LAYERS.index(SQUADMAN)
    return len(_LAYERS) if class_tag is None else _LAYERS.index((side, class_tag))
