"""Events: what happened in the client, only data; in JSON a line of the trace and a recording.

Every event has arena_unique_id and server_time, the client's clock of the server, None when the
client has none.
"""
from __future__ import absolute_import, division, print_function

from collections import namedtuple

from .hits import HitPoint
from .record import Record
from .snapshots import SnapshotVehicle

# Why the players changed (PlayersChanged.reason).
LIST_RECEIVED = 'list_received'
ADDED = 'added'
UPDATED = 'updated'


def _event(name, *fields):
    return namedtuple(name, ('arena_unique_id', 'server_time') + fields)


class VehicleSeen(Record, namedtuple('VehicleSeen', ('vehicle_descriptor', 'max_health'))):
    """The vehicle of a player as the client knows it now."""

    __slots__ = ()


class PlayerSeen(Record, namedtuple('PlayerSeen', (
        'battle_player_id', 'name', 'clan_abbrev', 'team', 'platoon', 'vehicle'))):
    """A player as the client knows it now; vehicle is None when the client does not know it."""

    __slots__ = ()
    NESTED = {'vehicle': VehicleSeen}


class SnapshotSeen(Record, namedtuple('SnapshotSeen', (
        'camera_rotation_x', 'camera_rotation_y', 'vehicles'))):
    """All vehicles the client knows of now."""

    __slots__ = ()
    NESTED = {'vehicles': SnapshotVehicle}


class BattleEventSeen(Record, namedtuple('BattleEventSeen', (
        'event_type', 'target_battle_player_id', 'details', 'count'))):
    """An element of BATTLE_EVENT."""

    __slots__ = ()


class AmmoSeen(Record, namedtuple('AmmoSeen', (
        'compact_descr', 'quantity', 'quantity_in_clip', 'previous_stage', 'end_time',
        'total_time', 'index'))):
    """An element of VEHICLE_AMMO."""

    __slots__ = ()


class DamageInfoSeen(Record, namedtuple('DamageInfoSeen', (
        'extra_index', 'damage_index', 'attacker_battle_player_id', 'equipment_id',
        'damage_ext_index'))):
    """An element of VEHICLE_DAMAGE_INFO."""

    __slots__ = ()


class ShotResultSeen(Record, namedtuple('ShotResultSeen', (
        'target_battle_player_id', 'hit_flags', 'gun_installation_index'))):
    """An element of CLIENT_SHOT_RESULT_DATA."""

    __slots__ = ()


class AvatarReady(Record, _event(
        'AvatarReady', 'client_version', 'client_realm', 'arena_type_id', 'arena_gui_type',
        'is_replay', 'recorder_id', 'players', 'wall_time')):
    """The player entered a battle or started a replay."""

    __slots__ = ()
    NESTED = {'players': PlayerSeen}


class ArenaPeriodChanged(Record, _event(
        'ArenaPeriodChanged', 'period', 'period_end_time', 'period_length', 'wall_time')):
    """The arena's period changed: waiting, prebattle, battle, after_battle."""

    __slots__ = ()


class PlayersChanged(Record, _event('PlayersChanged', 'reason', 'battle_player_id', 'players')):
    """The arena's list of the players changed; battle_player_id is None for the whole list."""

    __slots__ = ()
    NESTED = {'players': PlayerSeen}


class ShotDamageShown(Record, _event(
        'ShotDamageShown', 'target_battle_player_id', 'attacker_battle_player_id', 'hit_points',
        'effects_index', 'prefab_eff_index', 'damage', 'damage_factor', 'last_material_is_shield',
        'shell_velocity', 'gun_installation_index', 'players', 'snapshot')):
    """A shell hit a vehicle (Vehicle.showDamageFromShot)."""

    __slots__ = ()
    NESTED = {'hit_points': HitPoint, 'players': PlayerSeen, 'snapshot': SnapshotSeen}


class ExplosionDamageShown(Record, _event(
        'ExplosionDamageShown', 'target_battle_player_id', 'attacker_battle_player_id',
        'center_x', 'center_y', 'center_z', 'effects_index', 'damage', 'damage_factor',
        'gun_installation_index', 'players', 'snapshot')):
    """A high explosive shell burst near a vehicle (Vehicle.showDamageFromExplosion)."""

    __slots__ = ()
    NESTED = {'players': PlayerSeen, 'snapshot': SnapshotSeen}


class BattleEventsReceived(Record, _event('BattleEventsReceived', 'battle_player_id', 'events')):
    """Battle events of the player's vehicle (OwnVehicle.onBattleEvents)."""

    __slots__ = ()
    NESTED = {'events': BattleEventSeen}


class HitDirectionShown(Record, _event(
        'HitDirectionShown', 'hit_dir_yaw', 'attacker_battle_player_id', 'damage', 'crits',
        'is_blocked', 'is_shell_he', 'target_battle_player_id', 'attack_reason_id')):
    """A hit on the player's vehicle (OwnVehicle.showOwnVehicleHitDirection)."""

    __slots__ = ()


class AmmoChanged(Record, _event('AmmoChanged', 'battle_player_id', 'ammo')):
    """Ammo slots of the player's vehicle (OwnVehicle.vehicleAmmoList)."""

    __slots__ = ()
    NESTED = {'ammo': AmmoSeen}


class DamageInfoChanged(Record, _event('DamageInfoChanged', 'battle_player_id', 'damage_infos')):
    """Modules and crew of the player's vehicle (OwnVehicle.vehicleDamageInfoList)."""

    __slots__ = ()
    NESTED = {'damage_infos': DamageInfoSeen}


class ShotResultsShown(Record, _event('ShotResultsShown', 'results')):
    """What the player's shot did (PlayerAvatar.showShotResults)."""

    __slots__ = ()
    NESTED = {'results': ShotResultSeen}


class OtherVehicleDamagedDevicesShown(Record, _event(
        'OtherVehicleDamagedDevicesShown', 'target_battle_player_id', 'damaged_extras',
        'destroyed_extras')):
    """Modules of the vehicle the player aims at (PlayerAvatar.showOtherVehicleDamagedDevices)."""

    __slots__ = ()


class VehicleDestroyed(Record, _event(
        'VehicleDestroyed', 'battle_player_id', 'health', 'attacker_battle_player_id',
        'attack_reason_id')):
    """The player destroyed a vehicle (Vehicle.onHealthChanged)."""

    __slots__ = ()


class RoundFinished(Record, _event('RoundFinished', 'winner_team', 'reason')):
    """The battle finished; winner_team 0 is a draw."""

    __slots__ = ()


class AvatarLeft(Record, _event('AvatarLeft')):
    """The player left the battle or the replay."""

    __slots__ = ()


class BattleResultsReceived(Record, _event('BattleResultsReceived', 'is_winner')):
    """The server sent the results of a battle, also of one the player left before its end."""

    __slots__ = ()


EVENTS = {event.__name__: event for event in (
    AvatarReady, ArenaPeriodChanged, PlayersChanged, ShotDamageShown, ExplosionDamageShown,
    BattleEventsReceived, HitDirectionShown, AmmoChanged, DamageInfoChanged, ShotResultsShown,
    OtherVehicleDamagedDevicesShown, VehicleDestroyed, RoundFinished, AvatarLeft,
    BattleResultsReceived)}
