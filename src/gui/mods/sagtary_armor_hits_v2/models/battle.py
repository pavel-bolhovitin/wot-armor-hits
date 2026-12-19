# -*- coding: utf-8 -*-
"""Battle: one battle with everything the client told about it, and the records it is made of.

A player is the arena's vehicleID (battle_player_id), the same for the whole battle; the vehicle
under it can change. The fields and their units are described in v2-refactor-plan.md, "Файл боя".
"""
from __future__ import absolute_import, division, print_function

from collections import OrderedDict, namedtuple

from .record import Record

WIN = 'win'
DRAW = 'draw'
LOSE = 'lose'

PERIOD_BATTLE = 'battle'
PERIOD_AFTER_BATTLE = 'after_battle'

SHOT = 'shot'
EXPLOSION = 'explosion'

# The client's isWinner of the battle results.
_IS_WINNER_RESULTS = {1: WIN, 0: DRAW, -1: LOSE}


class Player(Record, namedtuple('Player', (
        'battle_player_id', 'is_recorder', 'name', 'clan_abbrev', 'team', 'platoon'))):
    """A player of the battle."""

    __slots__ = ()


class Vehicle(Record, namedtuple('Vehicle', (
        'battle_player_id', 'server_time', 'vehicle_descriptor', 'max_health'))):
    """A vehicle of a player from server_time on, its compact descriptor in hex."""

    __slots__ = ()


class HitPoint(Record, namedtuple('HitPoint', (
        'part_index', 'parent_part_index', 'start', 'end', 'hit_effect_code', 'hit_type',
        'shell_type', 'caliber'))):
    """A point of a hit, decoded by the client at the hit."""

    __slots__ = ()


class ShotHit(Record, namedtuple('ShotHit', (
        'kind', 'server_time', 'target_battle_player_id', 'attacker_battle_player_id',
        'hit_points', 'effects_index', 'prefab_eff_index', 'damage', 'damage_factor',
        'last_material_is_shield', 'shell_velocity', 'gun_installation_index'))):
    """A shell hit a vehicle; a point the client could not decode is None."""

    __slots__ = ()
    NESTED = {'hit_points': HitPoint}


class ExplosionHit(Record, namedtuple('ExplosionHit', (
        'kind', 'server_time', 'target_battle_player_id', 'attacker_battle_player_id', 'center',
        'effects_index', 'damage', 'damage_factor', 'gun_installation_index'))):
    """A high explosive shell burst near a vehicle or on it."""

    __slots__ = ()


class ShellParamsSwitcherStatus(Record, namedtuple('ShellParamsSwitcherStatus', (
        'state', 'end_time'))):
    """The state of the shell params switcher and when it ends."""

    __slots__ = ()


class ShellParamsSwitcherPublicStatus(Record, namedtuple('ShellParamsSwitcherPublicStatus', (
        'is_active', 'last_active_shot_timestamp'))):
    """Whether the calibrated mode is on and when the last shot in it was."""

    __slots__ = ()


class ShellParamsSwitcher(Record, namedtuple('ShellParamsSwitcher', ('status', 'public_status'))):
    """The vehicle's shell params switcher (standard or calibrated shots)."""

    __slots__ = ()
    NESTED = {'status': ShellParamsSwitcherStatus,
              'public_status': ShellParamsSwitcherPublicStatus}


class SnapshotVehicle(Record, namedtuple('SnapshotVehicle', (
        'battle_player_id', 'source', 'is_alive', 'position', 'rotation', 'health',
        'turret_rotation_y', 'gun_rotation_x', 'shell_params_switcher'))):
    """Where a vehicle was and, when source is "visible", its state."""

    __slots__ = ()
    NESTED = {'shell_params_switcher': ShellParamsSwitcher}


class Snapshot(Record, namedtuple('Snapshot', ('server_time', 'camera_rotation', 'vehicles'))):
    """All vehicles the client knew of at one moment."""

    __slots__ = ()
    NESTED = {'vehicles': SnapshotVehicle}


class BattleEvent(Record, namedtuple('BattleEvent', (
        'server_time', 'battle_player_id', 'event_type', 'target_battle_player_id', 'details',
        'count'))):
    """A battle event of the player's vehicle (BATTLE_EVENT)."""

    __slots__ = ()


class HitDirection(Record, namedtuple('HitDirection', (
        'server_time', 'hit_dir_yaw', 'attacker_battle_player_id', 'damage', 'crits', 'is_blocked',
        'is_shell_he', 'target_battle_player_id', 'attack_reason_id'))):
    """A hit on the player's vehicle as the hit indicator shows it (VEHICLE_HIT_DIRECTION)."""

    __slots__ = ()


class VehicleAmmo(Record, namedtuple('VehicleAmmo', (
        'server_time', 'battle_player_id', 'compact_descr', 'quantity', 'quantity_in_clip',
        'previous_stage', 'end_time', 'total_time', 'index'))):
    """A shell or a consumable of the player's vehicle (VEHICLE_AMMO)."""

    __slots__ = ()


class DamageInfo(Record, namedtuple('DamageInfo', (
        'server_time', 'battle_player_id', 'extra_index', 'damage_index',
        'attacker_battle_player_id', 'equipment_id', 'damage_ext_index'))):
    """A module or a crew member of the player's vehicle that changed (VEHICLE_DAMAGE_INFO)."""

    __slots__ = ()


class ShotResult(Record, namedtuple('ShotResult', (
        'server_time', 'target_battle_player_id', 'hit_flags', 'gun_installation_index'))):
    """What the player's shot did to one vehicle (CLIENT_SHOT_RESULT_DATA)."""

    __slots__ = ()


class OtherVehicleDamagedDevices(Record, namedtuple('OtherVehicleDamagedDevices', (
        'server_time', 'target_battle_player_id', 'damaged_extras', 'destroyed_extras'))):
    """The damaged modules of the vehicle the player aims at."""

    __slots__ = ()


_HIT_CLASSES = {SHOT: ShotHit, EXPLOSION: ExplosionHit}


def _hit_from_dict(data):
    return _HIT_CLASSES[data['kind']].from_dict(data)


# The fields of the file's "battle" object.
_BATTLE_FIELDS = ('arena_unique_id', 'arena_type_id', 'arena_gui_type', 'is_replay', 'started_at',
                  'start_server_time', 'end_server_time', 'team_result')
# The arrays of the file, in its order, and how an item is made from its JSON data.
_ARRAYS = (
    ('players', Player.from_dict),
    ('vehicles', Vehicle.from_dict),
    ('hits', _hit_from_dict),
    ('snapshots', Snapshot.from_dict),
    ('battle_events', BattleEvent.from_dict),
    ('hit_directions', HitDirection.from_dict),
    ('vehicle_ammo', VehicleAmmo.from_dict),
    ('damage_infos', DamageInfo.from_dict),
    ('shot_results', ShotResult.from_dict),
    ('other_vehicle_damaged_devices', OtherVehicleDamagedDevices.from_dict),
)


def vehicle_type_cd(vehicle_descriptor):
    """Return the vehicle type (intCD) of a compact descriptor in hex, as the client counts it.

    The client's formula: items.vehicles.getVehicleTypeCompactDescr.
    """
    header, type_low, type_high = [int(vehicle_descriptor[i:i + 2], 16) for i in (0, 2, 4)]
    nation = header >> 4 & 15
    vehicle_type_id = type_low + (type_high << 8 if header & 2 else 0)
    return 1 + (nation << 4) + (vehicle_type_id << 8)


def _merged(old, new):
    # A value the client does not know (None) never replaces one, an empty one replaces only None.
    return new if new is not None and (new or old is None) else old


class Battle(object):
    """One battle. It changes only through its methods; the arrays only grow, but for players."""

    def __init__(self, client_version, client_realm, arena_unique_id, arena_type_id,
                 arena_gui_type, is_replay, started_at=None, start_server_time=None,
                 end_server_time=None, team_result=None):
        self.client_version = client_version
        self.client_realm = client_realm
        self.arena_unique_id = arena_unique_id
        self.arena_type_id = arena_type_id
        self.arena_gui_type = arena_gui_type
        self.is_replay = is_replay
        self.started_at = started_at
        self.start_server_time = start_server_time
        self.end_server_time = end_server_time
        self.team_result = team_result
        for name, _ in _ARRAYS:
            setattr(self, name, [])

    @classmethod
    def start(cls, client_version, client_realm, arena_unique_id, arena_type_id, arena_gui_type,
              is_replay, recorder_id, players, server_time):
        """Make the battle the player entered, the recorder first of the players (PlayerSeen)."""
        battle = cls(client_version, client_realm, arena_unique_id, arena_type_id, arena_gui_type,
                     is_replay)
        for seen in sorted(players, key=lambda seen: seen.battle_player_id != recorder_id):
            battle.see_player(seen, server_time, is_recorder=seen.battle_player_id == recorder_id)
        return battle

    @property
    def recorder(self):
        """The player whose client records the battle."""
        return self.players[0]

    def _is_recorder(self, battle_player_id):
        # After the recorder's death the client gets the same data of the ally it watches: those
        # are not kept.
        return battle_player_id == self.recorder.battle_player_id

    def see_player(self, seen, server_time, is_recorder=False):
        """Add or update the player (PlayerSeen); add its vehicle when it is another one."""
        self._set_player(seen, is_recorder)
        if seen.vehicle is None:
            return
        last = self._last_vehicle(seen.battle_player_id)
        type_cd = vehicle_type_cd(seen.vehicle.vehicle_descriptor)
        if last is None or vehicle_type_cd(last.vehicle_descriptor) != type_cd:
            self.vehicles.append(Vehicle(
                battle_player_id=seen.battle_player_id,
                server_time=server_time,
                vehicle_descriptor=seen.vehicle.vehicle_descriptor,
                max_health=seen.vehicle.max_health))

    def _set_player(self, seen, is_recorder):
        for index, known in enumerate(self.players):
            if known.battle_player_id == seen.battle_player_id:
                self.players[index] = known._replace(
                    name=_merged(known.name, seen.name),
                    clan_abbrev=_merged(known.clan_abbrev, seen.clan_abbrev),
                    team=_merged(known.team, seen.team),
                    platoon=_merged(known.platoon, seen.platoon))
                return
        self.players.append(Player(
            battle_player_id=seen.battle_player_id,
            is_recorder=is_recorder,
            name=seen.name,
            clan_abbrev=seen.clan_abbrev,
            team=seen.team,
            platoon=seen.platoon))

    def _last_vehicle(self, battle_player_id):
        for vehicle in reversed(self.vehicles):
            if vehicle.battle_player_id == battle_player_id:
                return vehicle
        return None

    def change_period(self, period, period_end_time, period_length, server_time, wall_time):
        """Take the battle's start or end from the arena's period that began."""
        period_start = round(period_end_time - period_length, 3)
        if period == PERIOD_BATTLE:
            self.start_server_time = period_start
            self.started_at = round(wall_time - (server_time - period_start), 3)
        elif period == PERIOD_AFTER_BATTLE:
            self.end_server_time = period_start

    def finish_round(self, winner_team):
        """Set the result by the team that won, 0 for a draw."""
        if winner_team == 0:
            self._set_team_result(DRAW)
        else:
            self._set_team_result(WIN if winner_team == self.recorder.team else LOSE)

    def apply_results(self, is_winner):
        """Set the result by the battle results: 1 win, 0 draw, -1 defeat."""
        self._set_team_result(_IS_WINNER_RESULTS[is_winner])

    def _set_team_result(self, team_result):
        if self.team_result is None:
            self.team_result = team_result

    def add_shot_hit(self, hit):
        """Add a ShotHit."""
        self.hits.append(hit)

    def add_explosion_hit(self, hit):
        """Add an ExplosionHit."""
        self.hits.append(hit)

    def add_snapshot(self, server_time, seen):
        """Add the vehicles the client knew of (events.SnapshotSeen), once for a moment."""
        if not self.snapshots or self.snapshots[-1].server_time != server_time:
            self.snapshots.append(Snapshot(server_time, **seen._asdict()))

    def add_battle_events(self, server_time, battle_player_id, events):
        """Add the battle events (events.BattleEventSeen) when they are the recorder's."""
        if self._is_recorder(battle_player_id):
            self.battle_events.extend(
                BattleEvent(server_time, battle_player_id, **seen._asdict()) for seen in events)

    def add_hit_direction(self, hit_direction):
        """Add the HitDirection when the recorder was hit."""
        if self._is_recorder(hit_direction.target_battle_player_id):
            self.hit_directions.append(hit_direction)

    def add_vehicle_ammo(self, server_time, battle_player_id, ammo):
        """Add the ammo slots (events.AmmoSeen) when they are the recorder's."""
        if self._is_recorder(battle_player_id):
            self.vehicle_ammo.extend(
                VehicleAmmo(server_time, battle_player_id, **seen._asdict()) for seen in ammo)

    def add_damage_infos(self, server_time, battle_player_id, damage_infos):
        """Add the module changes (events.DamageInfoSeen) when they are the recorder's."""
        if self._is_recorder(battle_player_id):
            self.damage_infos.extend(
                DamageInfo(server_time, battle_player_id, **seen._asdict())
                for seen in damage_infos)

    def add_shot_results(self, server_time, results):
        """Add what a shot of the player did to each vehicle (events.ShotResultSeen)."""
        self.shot_results.extend(ShotResult(server_time, **seen._asdict()) for seen in results)

    def add_other_vehicle_damaged_devices(self, server_time, target_battle_player_id,
                                          damaged_extras, destroyed_extras):
        """Add the damaged modules of the vehicle the player aims at."""
        self.other_vehicle_damaged_devices.append(OtherVehicleDamagedDevices(
            server_time, target_battle_player_id, damaged_extras, destroyed_extras))

    def to_dict(self):
        """Return the battle as JSON data, the content of its file."""
        data = OrderedDict()
        data['client_version'] = self.client_version
        data['client_realm'] = self.client_realm
        data['battle'] = OrderedDict((name, getattr(self, name)) for name in _BATTLE_FIELDS)
        for name, _ in _ARRAYS:
            data[name] = [record.to_dict() for record in getattr(self, name)]
        return data

    @classmethod
    def from_dict(cls, data):
        """Make the battle from its JSON data."""
        battle = cls(data['client_version'], data['client_realm'], **data['battle'])
        for name, item_from_dict in _ARRAYS:
            setattr(battle, name, [item_from_dict(item) for item in data[name]])
        return battle

    def __eq__(self, other):
        return isinstance(other, Battle) and self.to_dict() == other.to_dict()

    def __ne__(self, other):
        return not self == other

    __hash__ = None
