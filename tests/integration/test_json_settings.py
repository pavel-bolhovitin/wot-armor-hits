from __future__ import absolute_import, division, print_function

import json

import pytest
from sagtary_armor_hits import config
from sagtary_armor_hits.storage.json_settings import JsonSettings


@pytest.fixture
def path(tmpdir):
    return tmpdir.join('config.json')


@pytest.fixture
def settings(path):
    return JsonSettings(str(path), config.DEFAULT_SETTINGS)


def test_without_a_file_the_defaults(settings):
    settings.load()
    assert settings.to_dict() == config.DEFAULT_SETTINGS


def test_the_file_over_the_defaults(settings, path):
    path.write('{"debug": true, "showButtonInModsMenu": false, '
               '"battleModes": {"random": "file"}, "armorOverlay": "no_armor"}')
    settings.load()
    assert settings.armor_overlay == 'no_armor'
    assert settings.debug is True
    assert settings.show_button_in_mods_menu is False
    assert settings.battle_modes['random'] == 'file'
    assert settings.battle_modes['fun'] == 'session'
    path.remove()
    settings.load()
    assert settings.to_dict() == config.DEFAULT_SETTINGS


def test_the_file_of_the_mod_before_2_0_0(settings, path):
    old = {'battleModes': {'random': 'file', 'competitive': 'session', 'training': 'off',
                           'fun': 'off', 'other': 'off'},
           'debug': True, 'showButtonInModsMenu': False, 'showFriendlyFire': True}
    path.write(json.dumps(old))
    settings.load()
    assert settings.to_dict() == {
        'battle_modes': old['battleModes'], 'debug': True, 'show_button_in_mods_menu': False,
        'show_friendly_fire': True, 'show_battle_timer_time': False,
        'armor_overlay': 'penetration'}
    settings.save()
    assert json.loads(path.read()) == dict(
        old, showBattleTimerTime=False, armorOverlay='penetration')


@pytest.mark.parametrize('text', ['{"debug": true', '', '[]', '{"debug": true,}'])
def test_a_broken_file_is_an_error_and_the_old_settings_stay(settings, path, text):
    path.write('{"battleModes": {"random": "file"}}')
    settings.load()
    path.write(text)
    with pytest.raises(ValueError):
        settings.load()
    assert settings.battle_modes['random'] == 'file'


@pytest.mark.parametrize('key, name, wrong', [
    ('debug', 'debug', 1), ('showButtonInModsMenu', 'show_button_in_mods_menu', 'no'),
    ('showFriendlyFire', 'show_friendly_fire', 0),
    ('showBattleTimerTime', 'show_battle_timer_time', None),
    ('armorOverlay', 'armor_overlay', 'thickness'), ('armorOverlay', 'armor_overlay', []),
    ('battleModes', 'battle_modes', 'file')])
def test_in_place_of_a_wrong_value_the_old_one(settings, path, caplog, key, name, wrong):
    path.write(json.dumps({'showFriendlyFire': True, key: wrong}))
    settings.load()
    expected = dict(config.DEFAULT_SETTINGS, show_friendly_fire=True)
    expected[name] = config.DEFAULT_SETTINGS[name]
    assert settings.to_dict() == expected
    record, = caplog.records
    assert record.getMessage() == '%s: %s cannot be %r' % (
        path, key, json.loads(json.dumps(wrong)))


def test_a_wrong_group_of_modes_does_not_change_the_others(settings, path, caplog):
    path.write('{"battleModes": {"random": "file"}}')
    settings.load()
    path.write('{"battleModes": {"random": "flie", "fun": "off", "new": "file"}}')
    settings.load()
    assert settings.battle_modes == dict(
        config.DEFAULT_SETTINGS['battle_modes'], random='file', fun='off')
    assert len(caplog.records) == 1
