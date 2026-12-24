"""Battles made of records with few words, for the queries: the players of tests/fakes.py."""
from __future__ import absolute_import, division, print_function

from fakes import ALLY, ARENA, ENEMY, HEAVY, LIGHT, MEDIUM, RECORDER
from sagtary_armor_hits_v2.models import events
from sagtary_armor_hits_v2.models.battle import (Battle, BattleEvent, DamageInfo, HitDirection,
                                                 Player, ShotResult, Vehicle, VehicleAmmo,
                                                 VehicleDeath)
from sagtary_armor_hits_v2.models.hits import EXPLOSION, SHOT, ExplosionHit, HitPoint, ShotHit

# Hit flags of a shot result (VEHICLE_HIT_FLAGS): a pierced hit with damage, a blocked one, a
# splash, the target killed, a module damaged.
PIERCED = 1048576 | 256 | 16
BLOCKED_FLAGS = 1048576 | 128
SPLASH = 2097152 | 8192
KILLED = 1
MODULE = 1024
# The track, the gun damaged (with MODULE), the target set on fire.
TRACK, GUN, FIRE = MODULE | 2048, MODULE | 4096, 4
# Shell kinds (SHELL_TYPES_LIST) and the events' shell types (BATTLE_LOG_SHELL_TYPES).
HOLLOW_CHARGE, HIGH_EXPLOSIVE, ARMOR_PIERCING = 0, 1, 2
LOG_ARMOR_PIERCING, LOG_HE_MODERN, NONE_SHELL_TYPE = 1, 5, 127
# Battle events (BATTLE_EVENT_TYPE).
TANKING, CRIT, DAMAGE, RECEIVED_CRIT, RECEIVED_DAMAGE = 5, 6, 7, 9, 10

_COLLECTIONS = {ShotHit: 'hits', ExplosionHit: 'hits', HitDirection: 'hit_directions',
                DamageInfo: 'damage_infos', ShotResult: 'shot_results',
                VehicleAmmo: 'vehicle_ammo', BattleEvent: 'battle_events',
                VehicleDeath: 'vehicle_deaths'}


def battle(*records, **fields):
    """A battle of the recorder, an enemy (team 2) and an ally, started at 100.0, with the
    records; fields: of Battle."""
    made = Battle('v.2.4.2.1 #1011', 'EU', ARENA, 1245, 1, False,
                  **dict(dict(start_server_time=100.0), **fields))
    for player_id, team, name in ((RECORDER, 1, 'Recorder'), (ENEMY, 2, 'Enemy'),
                                  (ALLY, 1, 'Ally')):
        made.players.append(Player(player_id, int(player_id == RECORDER), name, '', team, 0))
    for player_id, descriptor in ((RECORDER, HEAVY), (ENEMY, MEDIUM), (ALLY, LIGHT)):
        made.vehicles.append(Vehicle(player_id, 100.0, descriptor, 1650))
    for record in records:
        getattr(made, _COLLECTIONS[type(record)]).append(record)
    return made


def point(effect=4, shell_type=ARMOR_PIERCING):
    """A decoded point of a shell: its hit effect (VEHICLE_HIT_EFFECT), its shell kind."""
    return HitPoint(1, None, 0.1, 1.2, 2.3, 0.1, 1.1, 2.1, effect, 4, shell_type, 100.0)


def shot(server_time, target=RECORDER, attacker=ENEMY, damage=240, points=None):
    """A shell hit; points: its points, one of an armor piercing shell by default."""
    return ShotHit(SHOT, server_time, target, attacker, (point(),) if points is None else points,
                   3, 0, damage, 1, 0, 950.0, 0)


def explosion(server_time, target=RECORDER, attacker=ENEMY, damage=60):
    """A high explosive shell's burst."""
    return ExplosionHit(EXPLOSION, server_time, target, attacker, 101.9, 8.0, -31.5, 5, damage,
                        1, 0)


def direction(server_time, attacker=ENEMY, damage=240, crits=0, is_blocked=0, reason=0):
    """The hit indicator of a hit on the recorder."""
    return HitDirection(server_time, -1.8, attacker, damage, crits, is_blocked, 0, RECORDER,
                        reason)


def damage_info(server_time, attacker=ENEMY, code=4, extra_index=167):
    """A module of the recorder's vehicle changed; code: DAMAGE_INFO_CODES index;
    extra_index: client_stubs.EXTRAS."""
    return DamageInfo(server_time, RECORDER, extra_index, code, attacker, 0, 0)


def shot_result(server_time, target=ENEMY, flags=PIERCED):
    """What a shot of the recorder did to the target."""
    return ShotResult(server_time, target, flags, 0)


def death(server_time, health, target=ENEMY):
    """The recorder destroyed the target; health: 0 or a code (SPECIAL_VEHICLE_HEALTH)."""
    return VehicleDeath(server_time, target, health, RECORDER, 0)


def ammo(server_time, quantity, compact_descr=1290):
    """A slot of the recorder's ammo: how many shells (or consumables) of the item are left."""
    return VehicleAmmo(server_time, RECORDER, compact_descr, quantity, 1, 0, 0.0, -1, 0)


def event(server_time, event_type, target=ENEMY, value=240, count=1, shell_type=NONE_SHELL_TYPE,
          is_gold=0, mechanic_shot=0, attack_reason=0):
    """A battle event of the recorder's vehicle, packed like the server packs it
    (BATTLE_EVENT_TYPE.packDamage, packCrits); target: the other player of the event."""
    if event_type in (CRIT, RECEIVED_CRIT):
        details = (value << 24 | attack_reason << 16 | shell_type << 9 | is_gold << 8
                   | mechanic_shot << 49)
    else:
        details = (value << 25 | attack_reason << 17 | shell_type << 9 | is_gold << 8
                   | mechanic_shot << 51)
    return BattleEvent(server_time, RECORDER, event_type, target, details, count)


def snapshot(made, server_time, battle_player_id=ENEMY, last_calibrated_shot=None,
             has_switcher=True, health=1000):
    """Add a snapshot of the moment with the player's vehicle and its shell params switcher."""
    switcher = None
    if has_switcher:
        switcher = {'status': {'state': 1, 'end_time': 0.0},
                    'public_status': {'is_active': 1,
                                      'last_active_shot_timestamp': last_calibrated_shot or 0.0}}
    vehicle = {
        'battle_player_id': battle_player_id, 'is_visible': 1,
        'is_alive': int(health > 0),
        'position_x': 1.0, 'position_y': 2.0, 'position_z': 3.0, 'rotation_x': 0.0,
        'rotation_y': 0.0, 'rotation_z': 0.0, 'health': health, 'turret_rotation_y': 0.0,
        'gun_rotation_x': 0.0, 'shell_params_switcher': switcher}
    made.add_snapshot(server_time, events.SnapshotSeen.from_dict(
        {'camera_rotation_x': 0.1, 'camera_rotation_y': 1.5, 'vehicles': [vehicle]}))
