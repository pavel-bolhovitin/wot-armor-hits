# -*- coding: utf-8 -*-
"""The settings menu's presenter with the settings file and the battle files, and the client's
items."""
from __future__ import absolute_import, division, print_function

import json

import pytest
from fakes import FakeArchive, Mod, avatar_ready
from sagtary_armor_hits_v2 import config
from sagtary_armor_hits_v2.services.interfaces import Shell
from sagtary_armor_hits_v2.services.saved_battles import BattleFiles
from sagtary_armor_hits_v2.storage.json_settings import JsonSettings
from sagtary_armor_hits_v2.storage.memory_repository import InMemoryBattleRepository
from sagtary_armor_hits_v2.ui.hits_page.settings_menu import (SettingsMenuModel,
                                                              SettingsMenuPresenter)
from sagtary_armor_hits_v2.ui.vehicle_items import ClientVehicleItems

GROUPS = ['random', 'competitive', 'training', 'fun', 'other']


@pytest.fixture
def path(tmpdir):
    return tmpdir.join('settings', 'settings.json')


@pytest.fixture
def calls():
    return []


@pytest.fixture
def repository():
    return InMemoryBattleRepository(5)


@pytest.fixture
def archive():
    return FakeArchive()


@pytest.fixture
def menu(client, path, calls, repository, archive):
    settings = JsonSettings(str(path), config.DEFAULT_SETTINGS)
    return SettingsMenuPresenter(SettingsMenuModel(), settings,
                                 BattleFiles(repository, archive, 25),
                                 lambda: calls.append('changed'), lambda: calls.append('deleted'))


def fields(menu):
    values = menu._model.fields()
    return dict(values, texts=values['texts'].fields(),
                **{name: [item.fields() for item in values[name]]
                   for name in ('items', 'groups', 'savings')})


def battle(arena_unique_id):
    return Mod().handle(avatar_ready(arena_unique_id=arena_unique_id))


def test_the_menu(menu):
    menu.show()
    shown = fields(menu)
    assert shown['texts'] == {
        'title': 'Settings', 'keepBattles': 'Keep battles', 'saveBattle': 'Save battle to disk',
        'deleteBattles': 'Delete battles, also on disk',
        'deleteConfirm': 'Delete all battles and their files?', 'deleteChoice': 'Delete',
        'cancelChoice': 'Cancel', 'modPageBugs': 'Bug or idea? Links are on the mod page.',
        'modPageLike': 'The like button is there too.', 'openModPage': 'Open mod page',
        'modPageSite': 'wgmods.net'}
    assert shown['items'] == [
        {'key': 'show_battle_timer_time', 'label': 'Hit time as on the battle timer',
         'note': 'on: time left in the battle, off: time since its start', 'isOn': False},
        {'key': 'show_friendly_fire', 'label': 'Show friendly fire', 'note': '', 'isOn': False},
        {'key': 'show_button_in_mods_menu', 'label': 'Show the button in the mods menu',
         'note': 'game restart required', 'isOn': True},
        {'key': 'debug', 'label': 'Debug', 'note': '', 'isOn': False}]
    assert [(group['key'], group['label'], group['saving']) for group in shown['groups']] == [
        ('random', 'Random', 'session'), ('competitive', 'Competitive', 'session'),
        ('training', 'Training', 'session'), ('fun', 'Fun and events', 'session'),
        ('other', 'Other', 'session')]
    assert shown['savings'] == [{'id': 'off', 'label': 'Off'},
                                {'id': 'session', 'label': 'Session'},
                                {'id': 'file', 'label': 'To disk'}]
    assert (shown['canSave'], shown['canDelete']) == (False, False)


def test_the_menu_in_the_clients_language(menu, client):
    client.language = 'ru'
    menu.show()
    shown = fields(menu)
    assert (shown['texts']['saveBattle'], shown['items'][2]['note'], shown['groups'][3]['label'],
            shown['savings'][2]['label']) == (
        u'Сохранить бой на диск', u'требуется перезапуск игры', u'Развлекательные', u'На диск')


def test_a_click_turns_the_setting_over_and_writes_the_file(menu, path, calls):
    menu.show()
    for key in ('show_battle_timer_time', 'show_friendly_fire',
                'show_button_in_mods_menu', 'debug'):
        menu.toggle({'key': key})
    assert [item['isOn'] for item in fields(menu)['items']] == [True, True, False, True]
    saved = json.loads(path.read())
    assert saved['show_battle_timer_time'] is True
    assert (saved['show_friendly_fire'], saved['show_button_in_mods_menu'], saved['debug']) == (
        True, False, True)
    assert calls == ['changed'] * 4


def test_a_setting_not_of_the_menu_is_an_error(menu, calls):
    with pytest.raises(ValueError):
        menu.toggle({'key': 'armor_overlay'})
    assert calls == []


def test_a_way_of_keeping_a_groups_battles(menu, path, calls):
    menu.show()
    menu.set_saving({'group': 'training', 'saving': 'file'})
    menu.set_saving({'group': 'other', 'saving': 'off'})
    assert [group['saving'] for group in fields(menu)['groups']] == [
        'session', 'session', 'file', 'session', 'off']
    assert json.loads(path.read())['battle_modes'] == dict(
        config.DEFAULT_SETTINGS['battle_modes'], training='file', other='off')
    assert calls == ['changed', 'changed']


@pytest.mark.parametrize('args', [{'group': 'ranked', 'saving': 'file'},
                                  {'group': 'random', 'saving': 'disk'}])
def test_not_a_group_or_a_way_of_keeping_is_an_error(menu, path, calls, args):
    with pytest.raises(ValueError):
        menu.set_saving(args)
    assert (path.check(), calls) == (False, [])


def test_the_actions_need_a_selected_battle_and_battles(menu, repository):
    menu.show()
    repository.add(battle(5))
    menu.set_battle(5)
    assert (fields(menu)['canSave'], fields(menu)['canDelete']) == (True, True)
    menu.set_battle(None)
    assert (fields(menu)['canSave'], fields(menu)['canDelete']) == (False, True)


def test_the_save_writes_the_selected_battle_and_tells_it(menu, client, repository, archive):
    for arena_unique_id in (5, 6):
        repository.add(battle(arena_unique_id))
    menu.set_battle(6)
    menu.save_battle()
    assert list(archive.files) == [6]
    assert client.messages == [(u'Armor Hits v2: battle saved to C:\\battles\\battle_6.json',
                                'information', 'medium')]


def test_without_a_selected_battle_the_save_is_an_error(menu, archive):
    with pytest.raises(ValueError):
        menu.save_battle()
    assert archive.files == {}


def test_the_delete_deletes_the_battles_in_memory_and_on_disk(menu, client, repository, archive,
                                                              calls):
    for arena_unique_id in (5, 6):
        repository.add(battle(arena_unique_id))
        archive.save(battle(arena_unique_id))
    menu.set_battle(6)
    menu.delete_battles()
    assert (repository.all(), archive.files, calls) == ([], {}, ['deleted'])
    assert client.messages == [(u'Armor Hits v2: battles deleted', 'information', 'medium')]


def test_no_message_when_a_file_is_not_deleted(menu, client, repository, archive, calls):
    for arena_unique_id in (5, 6):
        repository.add(battle(arena_unique_id))
        archive.save(battle(arena_unique_id))
    archive.locked.add(6)
    menu.delete_battles()
    assert (repository.all(), list(archive.files), calls) == ([], [6], ['deleted'])
    assert client.messages == []


def test_the_link_opens_the_mod_page(menu, client):
    menu.open_mod_page()
    assert client.opened_links == ['https://wgmods.net/8076/']


def test_the_shells_of_the_clients_items(client):
    items = ClientVehicleItems()
    shells = items.gun_shells('011401')
    assert shells == (Shell(2, False, 85.0), Shell(2, True, 85.0), Shell(1, False, 152.0))
    assert items.gun_shells('011401') is shells
    assert items.shell(1802) == Shell(0, True, 105.0)
    assert items.shell(251) is None
    # A shell the client does not have.
    assert items.shell(1802 + 256) is None


def test_a_vehicle_the_client_does_not_have(client, caplog):
    items = ClientVehicleItems()
    assert [items.has_vehicle(vehicle) for vehicle in ('011401', '01ff01', '01ff01')] == [
        True, False, False]
    assert [record.getMessage() for record in caplog.records] == [
        'read the vehicle 01ff01 failed']
