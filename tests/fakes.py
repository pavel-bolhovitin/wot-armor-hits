"""Fakes of the storage, and events made with few words."""
from __future__ import absolute_import, division, print_function

import json
import logging
from collections import OrderedDict

from client_stubs import EXTRAS, GUN_SHELLS, SHELLS
from sagtary_armor_hits import config
from sagtary_armor_hits.app import make_handlers
from sagtary_armor_hits.game.error_boundary import error_boundary
from sagtary_armor_hits.models import events
from sagtary_armor_hits.models.battle import Battle
from sagtary_armor_hits.services.event_bus import EventBus
from sagtary_armor_hits.services.interfaces import BattleArchive, Saving, Shell, VehicleItems
from sagtary_armor_hits.storage.json_archive import JsonBattleArchive
from sagtary_armor_hits.storage.memory_repository import InMemoryBattleRepository

ARENA = 3112245891209364
RECORDER, ENEMY, ALLY = 7, 12, 15
# Compact descriptors of the vehicle types (client_stubs.VEHICLE_TYPES).
HEAVY, MEDIUM, LIGHT, SPG = '011401', '110501', '210601', '310701'


def config_file(settings):
    """The text of config.json with the settings {name: value}."""
    keys = {'debug': 'debug', 'show_button_in_mods_menu': 'showButtonInModsMenu',
            'show_friendly_fire': 'showFriendlyFire',
            'show_battle_timer_time': 'showBattleTimerTime', 'battle_modes': 'battleModes',
            'armor_overlay': 'armorOverlay'}
    return json.dumps({keys[name]: value for name, value in settings.items()})


def json_archive(folder):
    """The real archive of the folder (py.path)."""
    return JsonBattleArchive(str(folder), '2.0.0', error_boundary)


class FakeArchive(BattleArchive):
    """Keeps the files in memory: {arena_unique_id: the file's JSON text without the versions},
    the one saved last at the end. locked: the ids of the files that cannot be deleted."""

    def __init__(self):
        self.files = OrderedDict()
        self.locked = set()

    def save(self, battle):
        self.files.pop(battle.arena_unique_id, None)
        self.files[battle.arena_unique_id] = json.dumps(battle.to_dict())
        return u'C:\\battles\\battle_%d.json' % battle.arena_unique_id

    def delete_all(self):
        for arena_unique_id in set(self.files) - self.locked:
            del self.files[arena_unique_id]
        return not self.files

    def load(self, arena_unique_id):
        return Battle.from_dict(json.loads(self.files[arena_unique_id]))

    def count(self, except_ids=()):
        return len(set(self.files) - set(except_ids))

    def load_newest(self, count, except_ids=()):
        texts = [text for arena_unique_id, text in self.files.items()
                 if arena_unique_id not in except_ids]
        texts = texts[max(0, len(texts) - count):]
        return sorted((Battle.from_dict(json.loads(text)) for text in texts),
                      key=lambda battle: battle.started_at or 0)


class FakeVehicleItems(VehicleItems):
    """The shells of client_stubs: SHELLS by compact descriptor, GUN_SHELLS by vehicle."""

    def has_vehicle(self, vehicle_descriptor):
        return vehicle_descriptor in GUN_SHELLS

    def gun_shells(self, vehicle_descriptor):
        return tuple(Shell(*SHELLS[shell]) for shell in GUN_SHELLS[vehicle_descriptor])

    def shell(self, compact_descr):
        return Shell(*SHELLS[compact_descr]) if compact_descr in SHELLS else None

    def extra_name(self, vehicle_descriptor, extra_index):
        return EXTRAS[extra_index]


class FakeSettings(object):
    """Settings with one way of saving for all groups of modes."""

    def __init__(self, saving=Saving.FILE):
        self.battle_modes = dict.fromkeys(config.DEFAULT_SETTINGS['battle_modes'], saving)


class Mod(object):
    """The event bus with its handlers, without the client and files."""

    def __init__(self, saving=Saving.FILE, limit=50):
        self.repository = InMemoryBattleRepository(limit)
        self.archive = FakeArchive()
        quiet = logging.getLogger('tests.quiet')
        quiet.setLevel(logging.CRITICAL)
        self.bus = EventBus(make_handlers(self.repository, self.archive, FakeSettings(saving),
                                          lambda arena_gui_type: 'random', quiet), quiet)

    def handle(self, *happened):
        """Handle the events; return the battle of the last one, None when it is not in memory."""
        for event in happened:
            self.bus.handle(event)
        arena_unique_id = happened[-1].arena_unique_id
        if not self.repository.has(arena_unique_id):
            return None
        return self.repository.get(arena_unique_id)


def player_seen(battle_player_id, descriptor=HEAVY, name='', clan_abbrev='', team=1, platoon=0):
    """A player; its vehicle is not known with descriptor None."""
    vehicle = None if descriptor is None else events.VehicleSeen(descriptor, 1650)
    return events.PlayerSeen(battle_player_id, name, clan_abbrev, team, platoon, vehicle)


PLAYERS = (player_seen(RECORDER, HEAVY, 'Recorder'),
           player_seen(ENEMY, MEDIUM, 'Enemy', 'ABC', 2, 1),
           player_seen(ALLY, LIGHT, 'Ally'))


def avatar_ready(server_time=100.0, players=PLAYERS, is_replay=False, arena_unique_id=ARENA):
    """The recorder entered the battle."""
    return events.AvatarReady(
        arena_unique_id=arena_unique_id, server_time=server_time,
        client_version='v.2.4.2.1 #1011', client_realm='EU', arena_type_id=1245, arena_gui_type=1,
        is_replay=is_replay, recorder_id=RECORDER, players=players, wall_time=1765012300.0)


def players_changed(server_time, *players):
    """The client told the players again."""
    return events.PlayersChanged(ARENA, server_time, events.LIST_RECEIVED, None, players)


def _snapshot_seen():
    vehicle = {
        'battle_player_id': RECORDER, 'is_visible': 1, 'is_alive': 1,
        'position_x': 102.4, 'position_y': 8.1, 'position_z': -33.0,
        'rotation_x': 0.02, 'rotation_y': 1.571, 'rotation_z': 0.0, 'health': 1450,
        'turret_rotation_y': 0.368,
        'gun_rotation_x': -0.047, 'shell_params_switcher': {
            'status': {'state': 1, 'end_time': 0.0},
            'public_status': {'is_active': 1, 'last_active_shot_timestamp': 301.4}}}
    return events.SnapshotSeen.from_dict(
        {'camera_rotation_x': 0.1, 'camera_rotation_y': 1.5, 'vehicles': [vehicle]})


def shot(server_time, target=RECORDER, attacker=ENEMY, players=None, damage=240):
    """A shell hit the target."""
    if players is None:
        players = tuple(seen for seen in PLAYERS if seen.battle_player_id in (target, attacker))
    return events.ShotDamageShown.from_dict(dict(
        arena_unique_id=ARENA, server_time=server_time, target_battle_player_id=target,
        attacker_battle_player_id=attacker, hit_points=[{
            'part_index': 1, 'parent_part_index': None,
            'start_x': 0.1, 'start_y': 1.2, 'start_z': 2.3, 'end_x': 0.1, 'end_y': 1.1,
            'end_z': 2.1, 'hit_effect_code': 4, 'hit_type': 4, 'shell_type': 0,
            'caliber': 100.0}, None],
        effects_index=3, prefab_eff_index=0, damage=damage, damage_factor=1,
        last_material_is_shield=0, shell_velocity=950.0, gun_installation_index=0,
        players=[seen.to_dict() for seen in players], snapshot=_snapshot_seen().to_dict()))


def explosion(server_time, target=RECORDER, attacker=ENEMY):
    """A shell burst near the target."""
    return events.ExplosionDamageShown(
        ARENA, server_time, target, attacker, center_x=101.9, center_y=8.0, center_z=-31.5,
        effects_index=5,
        damage=60, damage_factor=1, gun_installation_index=0, players=PLAYERS[:2],
        snapshot=_snapshot_seen())


def whole_battle():
    """The events of a battle to its end, one of every class."""
    return [
        avatar_ready(),
        events.ArenaPeriodChanged(ARENA, 100.1, 'prebattle', 120.0, 30.0, 1765012300.1),
        events.ArenaPeriodChanged(ARENA, 120.5, 'battle', 1020.0, 900.0, 1765012320.5),
        events.AmmoChanged(ARENA, 121.0, RECORDER, (events.AmmoSeen(1290, 29, 1, 0, 0.0, -1, 0),)),
        players_changed(130.0, *PLAYERS),
        shot(301.5),
        events.BattleEventsReceived(
            ARENA, 301.5, RECORDER, (events.BattleEventSeen(10, ENEMY, 2243011773726992, 1),)),
        events.HitDirectionShown(ARENA, 301.5, -1.8, ENEMY, 240, 0, 0, 0, RECORDER, 0),
        events.DamageInfoChanged(
            ARENA, 301.6, RECORDER, (events.DamageInfoSeen(167, 4, ENEMY, 0, 0),)),
        shot(302.4, target=ENEMY, attacker=RECORDER),
        events.ShotResultsShown(ARENA, 302.4, (events.ShotResultSeen(ENEMY, 1048848, 0),)),
        events.OtherVehicleDamagedDevicesShown(ARENA, 302.9, ENEMY, (64, 66), ()),
        events.VehicleDestroyed(ARENA, 302.9, ENEMY, -13, RECORDER, 0),
        explosion(315.0),
        explosion(315.0, target=ENEMY, attacker=RECORDER),
        players_changed(320.0, PLAYERS[0]._replace(platoon=2), *PLAYERS[1:]),
        events.ArenaPeriodChanged(ARENA, 545.4, 'after_battle', 575.3, 30.0, 1765012745.4),
        events.RoundFinished(ARENA, 545.5, 1, 1),
        events.AvatarLeft(ARENA, None),
        events.BattleResultsReceived(ARENA, None, 1),
    ]
