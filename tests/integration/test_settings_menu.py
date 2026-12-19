# -*- coding: utf-8 -*-
"""The settings menu's presenter with the settings file, and the client's items."""
from __future__ import absolute_import, division, print_function

import json

import pytest
from sagtary_armor_hits_v2 import config
from sagtary_armor_hits_v2.services.interfaces import Shell
from sagtary_armor_hits_v2.storage.json_settings import JsonSettings
from sagtary_armor_hits_v2.ui.hits_page.settings_menu import (SettingsMenuModel,
                                                              SettingsMenuPresenter)
from sagtary_armor_hits_v2.ui.vehicle_items import ClientVehicleItems


@pytest.fixture
def path(tmpdir):
    return tmpdir.join('settings', 'settings.json')


@pytest.fixture
def changes():
    return []


@pytest.fixture
def menu(client, path, changes):
    settings = JsonSettings(str(path), config.DEFAULT_SETTINGS)
    return SettingsMenuPresenter(SettingsMenuModel(), settings, lambda: changes.append(1))


def items(menu):
    values = menu._model.fields()
    return values['title'], [item.fields() for item in values['items']]


def test_the_settings_of_the_menu(menu, client):
    client.language = 'ru'
    menu.show()
    assert items(menu) == ('Settings', [{'key': 'show_friendly_fire',
                                         'label': u'Показывать огонь по своим', 'isOn': False}])


def test_a_click_turns_the_setting_over_and_writes_the_file(menu, path, changes):
    menu.show()
    menu.toggle({'key': 'show_friendly_fire'})
    assert items(menu)[1][0]['isOn'] is True
    assert json.loads(path.read())['show_friendly_fire'] is True
    assert changes == [1]
    menu.toggle({'key': 'show_friendly_fire'})
    assert json.loads(path.read()) == config.DEFAULT_SETTINGS


def test_a_setting_not_of_the_menu_is_an_error(menu, changes):
    with pytest.raises(ValueError):
        menu.toggle({'key': 'debug'})
    assert changes == []


def test_the_shells_of_the_clients_items(client):
    items = ClientVehicleItems()
    shells = items.gun_shells('011401')
    assert shells == (Shell(2, False), Shell(2, True), Shell(1, False))
    assert items.gun_shells('011401') is shells
    assert items.shell(1802) == Shell(0, True)
    assert items.shell(251) is None
