"""The whole mod on the stubs of the client: the calls of a battle, its file and its trace."""
from __future__ import absolute_import, division, print_function

import json
import logging

import pytest
from client_stubs import (BATTLE_RESULTS, Message, OwnVehicleBase, PlayerAvatar, Vehicle,
                          hit_point)
from fakes import Mod
from sagtary_armor_hits_v2 import config
from sagtary_armor_hits_v2.app import App
from sagtary_armor_hits_v2.models.events import EVENTS

BATTLES = config.BATTLES_DIR
TRACES = config.TRACE_DIR
SAVED = {'debug': False, 'show_button_in_mods_menu': True, 'show_friendly_fire': False,
         'battle_modes': dict.fromkeys(config.DEFAULT_SETTINGS['battle_modes'], 'file'),
         'armor_overlay': 'penetration'}
DEBUG = dict(SAVED, debug=True)
HOOKED = (Vehicle, OwnVehicleBase, PlayerAvatar)


@pytest.fixture
def write_settings(game_folder):
    def write(settings):
        game_folder.join(config.SETTINGS_PATH).write(json.dumps(settings), ensure=True)
    return write


@pytest.fixture
def app(client, game_folder):
    app = App('2.0.0')
    yield app
    app.stop()


def battle_file(game_folder, client):
    path = game_folder.join(BATTLES, 'battle_%d.json' % client.avatar.arenaUniqueID)
    return json.loads(path.read())


def trace_lines(game_folder, kind):
    path, = [path for path in game_folder.join(TRACES).listdir() if '_%s' % kind in path.basename]
    return [json.loads(line) for line in path.readlines()]


def messages(caplog):
    return [record.getMessage() for record in caplog.records]


def test_a_battle_in_its_file(app, client, game_folder, write_settings, caplog):
    write_settings(SAVED)
    app.start()
    client.play_battle()
    data = battle_file(game_folder, client)
    assert data['hits']['kind'] == [0, 0, 1]
    assert data['battle']['team_result'] == 'win'
    assert data['battle']['start_server_time'] == 120.0
    assert len(data['snapshots']['server_time']) == 3
    for records in ('battle_events', 'hit_directions', 'vehicle_ammo', 'damage_infos',
                    'shot_results'):
        assert len(data[records]['server_time']) == 1, records
    assert len(data['other_vehicle_damaged_devices']) == 1
    assert data['players']['platoon'] == [0, 1, 2]
    assert messages(caplog) == []
    assert not game_folder.join(TRACES).check()


def test_the_server_time_is_in_milliseconds(app, client, game_folder, write_settings):
    write_settings(DEBUG)
    app.start()
    # The client's clock at the start of a replay, then in it.
    client.server_time = 4.589981902935866e-72
    client.player_events.onAvatarReady()
    client.server_time = 60030.45592821307
    client.shoot(client.recorder, client.ENEMY, hit_point())
    times = [line['server_time'] for line in trace_lines(game_folder, 'battle')
             if line['kind'] == 'event']
    assert times == [0.0, 60030.456]


def test_the_trace_has_all_the_battle_needs(app, client, game_folder, write_settings):
    write_settings(DEBUG)
    app.start()
    client.play_battle()
    lines = trace_lines(game_folder, 'battle')
    assert lines[0]['name'] == 'trace_started'
    assert lines[0]['data'] == {
        'app_version': '2.0.0', 'client_version': 'v.2.4.2.1 #1011', 'settings': DEBUG}
    happened = [EVENTS[line['name']].from_dict(line['data'])
                for line in lines if line['kind'] == 'event']
    assert {type(event).__name__ for event in happened} == set(EVENTS)
    data = battle_file(game_folder, client)
    del data['format_version'], data['app_version']
    assert json.loads(json.dumps(Mod().handle(*happened).to_dict())) == data


def test_a_broken_battle_file_stops_the_start(app, game_folder):
    game_folder.join(BATTLES, 'battle_1.json').write('{', ensure=True)
    with pytest.raises(ValueError):
        app.start()


def test_the_trace_of_the_start(app, client, game_folder, write_settings):
    write_settings(DEBUG)
    app.start()
    client.player_events.onAccountShowGUI({})
    assert [line['name'] for line in trace_lines(game_folder, 'start')] == [
        'trace_started', 'battles_loaded', 'app_started', 'onAccountShowGUI']


def test_the_raw_calls_in_the_trace(app, client, game_folder, write_settings):
    write_settings(DEBUG)
    app.start()
    client.play_battle()
    calls = {line['name']: line for line in trace_lines(game_folder, 'battle')
             if line['kind'] == 'game'}
    shot = calls['Vehicle.showDamageFromShot']
    assert (shot['data']['entity_id'], shot['server_time']) == (client.ENEMY, 302.4)
    assert shot['data']['args'][1][0]['segment'] == 1
    # Only these two of the battle results: the rest is the player's account.
    assert calls['battleResults']['data']['args'] == [client.avatar.arenaUniqueID, 1]
    assert calls['OwnVehicleBase.onBattleEvents']['data']['entity_id'] == client.RECORDER


def test_the_health_the_client_keeps_is_in_the_trace(app, client, game_folder, write_settings):
    write_settings(DEBUG)
    app.start()
    client.player_events.onAvatarReady()
    # The ally is far away: the client has no entity of it, only the server's call.
    client.avatar.onVehicleHealthChanged(client.ALLY, 700, client.ENEMY, 0, 0)
    client.avatar.battle_field.setVehicleVisible(client.ENEMY, 1450)
    client.shoot(client.enemy, client.RECORDER, hit_point())
    # A hit the battle does not keep, then a mode without the controller.
    client.shoot(client.enemy, client.ALLY, hit_point())
    client.controllers.battleField = None
    client.shoot(client.enemy, client.RECORDER, hit_point())
    lines = [line for line in trace_lines(game_folder, 'battle') if line['kind'] == 'game']
    calls = {line['name']: line['data'] for line in lines}
    assert calls['VehicleHealthBroadcastListenerComponent.onVehicleHealthChanged'] == {
        'entity_id': client.avatar.id, 'args': [client.ALLY, 700, client.ENEMY, 0, 0]}
    assert calls['BattleFieldCtrl.setVehicleHealth'] == {
        'entity_id': None, 'args': [client.ALLY, 700]}
    assert calls['BattleFieldCtrl.setVehicleVisible'] == {
        'entity_id': None, 'args': [client.ENEMY, 1450]}
    entity_health = {'7': 1450, '12': 1450, '15': None}
    assert [line['data'] for line in lines
            if line['name'] == 'BattleFieldCtrl.getVehicleHealthInfo'] == [
        {'result': {'7': [1650, 1650], '12': [1650, 1650], '15': [1650, 1650]},
         'entity_health': entity_health},
        {'result': {'7': [1650, 1650], '12': [1450, 1650], '15': [700, 1650]},
         'entity_health': entity_health},
        {'result': None, 'entity_health': entity_health}]


def test_a_hit_on_a_destroyed_vehicle_is_only_in_the_trace(app, client, game_folder,
                                                           write_settings):
    write_settings(DEBUG)
    app.start()
    client.player_events.onAvatarReady()
    # The shell that destroys the vehicle comes before its health changes.
    client.shoot(client.enemy, client.RECORDER, hit_point())
    client.server_time = 101.0
    client.enemy.health = 0
    client.shoot(client.enemy, client.RECORDER, hit_point())
    client.explode(client.enemy, client.RECORDER)
    client.player_events.onAvatarBecomeNonPlayer()
    data = battle_file(game_folder, client)
    assert data['hits']['server_time'] == [100.0]
    assert data['snapshots']['server_time'] == [100.0]
    calls = [line['name'] for line in trace_lines(game_folder, 'battle') if line['kind'] == 'game']
    assert calls.count('Vehicle.showDamageFromShot') == 2
    assert calls.count('Vehicle.showDamageFromExplosion') == 1


def test_a_hit_without_the_recorder_is_only_in_the_trace(app, client, game_folder,
                                                         write_settings):
    write_settings(DEBUG)
    app.start()
    client.player_events.onAvatarReady()
    client.shoot(client.enemy, client.ALLY, hit_point())
    client.explode(client.enemy, client.ALLY)
    client.server_time = 101.0
    client.shoot(client.enemy, client.RECORDER, hit_point())
    client.player_events.onAvatarBecomeNonPlayer()
    data = battle_file(game_folder, client)
    assert data['hits']['attacker_battle_player_id'] == [client.RECORDER]
    assert data['snapshots']['server_time'] == [101.0]
    calls = [line['name'] for line in trace_lines(game_folder, 'battle') if line['kind'] == 'game']
    assert calls.count('Vehicle.showDamageFromShot') == 2
    assert calls.count('Vehicle.showDamageFromExplosion') == 1


def test_settings_change_between_battles(app, client, game_folder, write_settings):
    app.start()
    client.play_battle()
    assert not game_folder.join(BATTLES).check()
    write_settings(DEBUG)
    client.play_battle()
    assert battle_file(game_folder, client)['battle']['team_result'] == 'win'
    assert len(game_folder.join(TRACES).listdir()) == 1


def test_calls_out_of_a_battle_are_not_handled(app, client, caplog):
    app.start()
    client.shoot(client.recorder, client.ENEMY, hit_point())
    client.player_events.onRoundFinished(1, 1)
    client.player_events.onAvatarBecomeNonPlayer()
    client.send_results(1, arena_unique_id=42)
    client.service_channel.onChatMessageReceived(1, None)
    client.service_channel.onChatMessageReceived(1, Message(BATTLE_RESULTS + 1, {'a': 1}))
    client.service_channel.onChatMessageReceived(1, Message(BATTLE_RESULTS, None))
    assert messages(caplog) == []


def test_an_error_does_not_reach_the_client(app, client, game_folder, write_settings, caplog):
    write_settings(SAVED)
    app.start()
    client.player_events.onAvatarReady()
    heard = []
    client.arena.onVehicleUpdated += heard.append
    descriptor = client.enemy.typeDescriptor
    client.enemy.typeDescriptor = client.arena.vehicles[client.ENEMY]['vehicleType'] = 'broken'
    assert client.shoot(client.recorder, client.ENEMY, hit_point()) == 'client'
    client.arena.onVehicleUpdated(client.ENEMY)
    assert heard == [client.ENEMY]
    assert messages(caplog) == ['Vehicle.showDamageFromShot failed', 'onVehicleUpdated failed']
    # The next calls work again.
    client.enemy.typeDescriptor = client.arena.vehicles[client.ENEMY]['vehicleType'] = descriptor
    client.shoot(client.recorder, client.ENEMY, hit_point())
    client.player_events.onAvatarBecomeNonPlayer()
    assert len(battle_file(game_folder, client)['hits']['kind']) == 1


def test_without_avatar_ready_each_event_is_an_error(app, client, write_settings, caplog):
    app.start()
    write_settings({'battle_modes': {'random': 'flie'}})
    client.player_events.onAvatarReady()
    client.shoot(client.recorder, client.ENEMY, hit_point())
    client.player_events.onAvatarBecomeNonPlayer()
    assert [record.exc_info[0].__name__ for record in caplog.records] == [
        'ValueError', 'BattleNotFound', 'BattleNotFound']


def test_stop_leaves_nothing_in_the_client(client, game_folder, write_settings):
    write_settings(DEBUG)
    methods = [dict(vars(cls)) for cls in HOOKED]
    app = App('2.0.0')
    app.start()
    client.player_events.onAvatarReady()
    app.stop()
    assert [dict(vars(cls)) for cls in HOOKED] == methods
    events, arena = client.player_events, client.arena
    for event in (events.onAvatarReady, events.onAccountShowGUI, events.onRoundFinished,
                  events.onAvatarBecomeNonPlayer, client.service_channel.onChatMessageReceived,
                  arena.onPeriodChange, arena.onNewVehicleListReceived, arena.onVehicleAdded,
                  arena.onVehicleUpdated):
        assert event == []


def test_the_logs_of_others_are_not_touched(app, client, write_settings):
    write_settings(DEBUG)
    root, other = logging.getLogger(), logging.getLogger('another.mod')
    before = (root.level, list(root.handlers), other.level, other.disabled)
    app.start()
    client.play_battle()
    assert (root.level, list(root.handlers), other.level, other.disabled) == before
