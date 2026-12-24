# -*- coding: utf-8 -*-
"""Battle: one battle with everything the client told about it, and the records it is made of.

A player is the arena's vehicleID (battle_player_id), the same for the whole battle; the vehicle
under it can change. The fields and their units are described in v2-refactor-plan.md, "Файл боя".
"""
from __future__ import absolute_import, division, print_function

from collections import OrderedDict, namedtuple

from .columns import FLOAT, Table
from .hits import Hits
from .record import Record
from .snapshots import Snapshots

WIN = 'win'
DRAW = 'draw'
LOSE = 'lose'

PERIOD_BATTLE = 'battle'
PERIOD_AFTER_BATTLE = 'after_battle'

# The client's isWinner of the battle results.
_IS_WINNER_RESULTS = {1: WIN, 0: DRAW, -1: LOSE}


class Player(Record, namedtuple('Player', (
        'battle_player_id', 'is_recorder', 'name', 'clan_abbrev', 'team', 'platoon'))):
    """A player of the battle; is_recorder 1 for the player whose client records it, else 0."""

    __slots__ = ()
    TYPES = {'battle_player_id': 'i', 'is_recorder': 'b', 'team': 'b', 'platoon': 'b'}


class Vehicle(Record, namedtuple('Vehicle', (
        'battle_player_id', 'server_time', 'vehicle_descriptor', 'max_health'))):
    """A vehicle of a player from server_time on, its compact descriptor in hex."""

    __slots__ = ()
    TYPES = {'battle_player_id': 'i', 'server_time': FLOAT, 'max_health': 'i'}


class BattleEvent(Record, namedtuple('BattleEvent', (
        'server_time', 'battle_player_id', 'event_type', 'target_battle_player_id', 'details',
        'count'))):
    """A battle event of the player's vehicle (BATTLE_EVENT)."""

    __slots__ = ()
    # details can be over 2 ** 53, array.array has no 64 bit integer: a list.
    TYPES = {'server_time': FLOAT, 'battle_player_id': 'i', 'event_type': 'i',
             'target_battle_player_id': 'i', 'count': 'i'}


class HitDirection(Record, namedtuple('HitDirection', (
        'server_time', 'hit_dir_yaw', 'attacker_battle_player_id', 'damage', 'crits', 'is_blocked',
        'is_shell_he', 'target_battle_player_id', 'attack_reason_id'))):
    """A hit on the player's vehicle as the hit indicator shows it (VEHICLE_HIT_DIRECTION)."""

    __slots__ = ()
    # crits is a mask of 32 bits: unsigned.
    TYPES = {'server_time': FLOAT, 'hit_dir_yaw': FLOAT, 'attacker_battle_player_id': 'i',
             'damage': 'i', 'crits': 'I', 'is_blocked': 'b', 'is_shell_he': 'b',
             'target_battle_player_id': 'i', 'attack_reason_id': 'i'}


class VehicleAmmo(Record, namedtuple('VehicleAmmo', (
        'server_time', 'battle_player_id', 'compact_descr', 'quantity', 'quantity_in_clip',
        'previous_stage', 'end_time', 'total_time', 'index'))):
    """A shell or a consumable of the player's vehicle (VEHICLE_AMMO)."""

    __slots__ = ()
    TYPES = {'server_time': FLOAT, 'battle_player_id': 'i', 'compact_descr': 'i', 'quantity': 'i',
             'quantity_in_clip': 'i', 'previous_stage': 'i', 'end_time': FLOAT,
             'total_time': 'i', 'index': 'i'}


class DamageInfo(Record, namedtuple('DamageInfo', (
        'server_time', 'battle_player_id', 'extra_index', 'damage_index',
        'attacker_battle_player_id', 'equipment_id', 'damage_ext_index'))):
    """A module or a crew member of the player's vehicle that changed (VEHICLE_DAMAGE_INFO)."""

    __slots__ = ()
    TYPES = {'server_time': FLOAT, 'battle_player_id': 'i', 'extra_index': 'i',
             'damage_index': 'i', 'attacker_battle_player_id': 'i', 'equipment_id': 'i',
             'damage_ext_index': 'i'}


class ShotResult(Record, namedtuple('ShotResult', (
        'server_time', 'target_battle_player_id', 'hit_flags', 'gun_installation_index'))):
    """What the player's shot did to one vehicle (CLIENT_SHOT_RESULT_DATA)."""

    __slots__ = ()
    # hit_flags is a mask of 32 bits: unsigned.
    TYPES = {'server_time': FLOAT, 'target_battle_player_id': 'i', 'hit_flags': 'I',
             'gun_installation_index': 'i'}


class OtherVehicleDamagedDevices(Record, namedtuple('OtherVehicleDamagedDevices', (
        'server_time', 'target_battle_player_id', 'damaged_extras', 'destroyed_extras'))):
    """The damaged modules of the vehicle the player aims at."""

    __slots__ = ()


class VehicleDeath(Record, namedtuple('VehicleDeath', (
        'server_time', 'battle_player_id', 'health', 'attacker_battle_player_id',
        'attack_reason_id'))):
    """A vehicle the recorder destroyed. health: 0 or a code below it that tells what destroyed
    the vehicle (SPECIAL_VEHICLE_HEALTH)."""

    __slots__ = ()
    TYPES = {'server_time': FLOAT, 'battle_player_id': 'i', 'health': 'i',
             'attacker_battle_player_id': 'i', 'attack_reason_id': 'i'}


# The fields of the file's "battle" object.
_BATTLE_FIELDS = ('arena_unique_id', 'arena_type_id', 'arena_gui_type', 'is_replay', 'started_at',
                  'start_server_time', 'end_server_time', 'time_limit', 'team_result')


def _table(record_class):
    # Records kept as columns (Table): how the collection is made empty and from its JSON data.
    return (lambda: Table(record_class),
            lambda data: Table.from_dict(record_class, data))


def _list(item_from_dict):
    # A list of records, for the records with lists of any length in their fields.
    return (list, lambda items: [item_from_dict(item) for item in items])


# The collections of the file, in its order: how each is made empty and from its JSON data.
_COLLECTIONS = (
    ('players', _table(Player)),
    ('vehicles', _table(Vehicle)),
    ('hits', (Hits, Hits.from_dict)),
    ('snapshots', (Snapshots, Snapshots.from_dict)),
    ('battle_events', _table(BattleEvent)),
    ('hit_directions', _table(HitDirection)),
    ('vehicle_ammo', _table(VehicleAmmo)),
    ('damage_infos', _table(DamageInfo)),
    ('shot_results', _table(ShotResult)),
    ('other_vehicle_damaged_devices', _list(OtherVehicleDamagedDevices.from_dict)),
    ('vehicle_deaths', _table(VehicleDeath)),
)
# The collections the file has only when they are not empty.
_OPTIONAL_COLLECTIONS = ('vehicle_deaths',)


def _collection_to_dict(collection):
    if isinstance(collection, list):
        return [record.to_dict() for record in collection]
    return collection.to_dict()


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
    """One battle. It changes only through its methods; the collections only grow, but players."""

    def __init__(self, client_version, client_realm, arena_unique_id, arena_type_id,
                 arena_gui_type, is_replay, started_at=None, start_server_time=None,
                 end_server_time=None, time_limit=None, team_result=None):
        self.client_version = client_version
        self.client_realm = client_realm
        self.arena_unique_id = arena_unique_id
        self.arena_type_id = arena_type_id
        self.arena_gui_type = arena_gui_type
        self.is_replay = is_replay
        self.started_at = started_at
        self.start_server_time = start_server_time
        self.end_server_time = end_server_time
        # The seconds the battle is given, the battle timer's at the start.
        self.time_limit = time_limit
        self.team_result = team_result
        for name, (empty, _) in _COLLECTIONS:
            setattr(self, name, empty())

    @classmethod
    def start(cls, client_version, client_realm, arena_unique_id, arena_type_id, arena_gui_type,
              is_replay, recorder_id, players, server_time):
        """Make the battle the player entered, the recorder first of the players (PlayerSeen)."""
        battle = cls(client_version, client_realm, arena_unique_id, arena_type_id, arena_gui_type,
                     is_replay)
        for seen in sorted(players, key=lambda seen: seen.battle_player_id != recorder_id):
            battle.see_player(seen, server_time,
                              is_recorder=int(seen.battle_player_id == recorder_id))
        return battle

    @property
    def recorder(self):
        """The player whose client records the battle."""
        return self.players[0]

    def _is_recorder(self, battle_player_id):
        # After the recorder's death the client gets the same data of the ally it watches: those
        # are not kept.
        return battle_player_id == self.recorder.battle_player_id

    def see_player(self, seen, server_time, is_recorder=0):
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
        """Take the battle's start and time limit or its end from the arena's period that began."""
        period_start = round(period_end_time - period_length, 3)
        if period == PERIOD_BATTLE:
            self.start_server_time = period_start
            self.time_limit = period_length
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
        self.snapshots.add(server_time, seen)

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

    def add_vehicle_death(self, vehicle_death):
        """Add the VehicleDeath when the recorder destroyed the vehicle."""
        if self._is_recorder(vehicle_death.attacker_battle_player_id):
            self.vehicle_deaths.append(vehicle_death)

    def to_dict(self):
        """Return the battle as JSON data, the content of its file."""
        data = OrderedDict()
        data['client_version'] = self.client_version
        data['client_realm'] = self.client_realm
        data['battle'] = OrderedDict((name, getattr(self, name)) for name in _BATTLE_FIELDS)
        for name, _ in _COLLECTIONS:
            collection = getattr(self, name)
            if len(collection) or name not in _OPTIONAL_COLLECTIONS:
                data[name] = _collection_to_dict(collection)
        return data

    @classmethod
    def from_dict(cls, data):
        """Make the battle from its JSON data."""
        battle = cls(data['client_version'], data['client_realm'], **data['battle'])
        for name, (_, from_dict) in _COLLECTIONS:
            if name in data or name not in _OPTIONAL_COLLECTIONS:
                setattr(battle, name, from_dict(data[name]))
        return battle

    def __eq__(self, other):
        return isinstance(other, Battle) and self.to_dict() == other.to_dict()

    def __ne__(self, other):
        return not self == other

    __hash__ = None
