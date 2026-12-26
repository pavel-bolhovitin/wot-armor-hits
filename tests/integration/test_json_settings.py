from __future__ import absolute_import, division, print_function

import json

import pytest
from sagtary_armor_hits_v2 import config
from sagtary_armor_hits_v2.storage.json_settings import JsonSettings


@pytest.fixture
def path(tmpdir):
    return tmpdir.join('settings.json')


@pytest.fixture
def settings(path):
    return JsonSettings(str(path), config.DEFAULT_SETTINGS)


def test_without_a_file_the_defaults(settings):
    settings.load()
    assert settings.to_dict() == config.DEFAULT_SETTINGS


def test_the_file_over_the_defaults(settings, path):
    path.write('{"debug": true, "show_button_in_mods_menu": false, '
               '"battle_modes": {"random": "file"}, "armor_overlay": "no_armor"}')
    settings.load()
    assert settings.armor_overlay == 'no_armor'
    assert settings.debug is True
    assert settings.show_button_in_mods_menu is False
    assert settings.battle_modes['random'] == 'file'
    assert settings.battle_modes['fun'] == 'session'
    path.remove()
    settings.load()
    assert settings.to_dict() == config.DEFAULT_SETTINGS


@pytest.mark.parametrize('text', ['{"debug": true', '', '[]', '{"debug": true,}'])
def test_a_broken_file_is_an_error_and_the_old_settings_stay(settings, path, text):
    path.write('{"battle_modes": {"random": "file"}}')
    settings.load()
    path.write(text)
    with pytest.raises(ValueError):
        settings.load()
    assert settings.battle_modes['random'] == 'file'


@pytest.mark.parametrize('name, wrong', [
    ('debug', 1), ('show_button_in_mods_menu', 'no'), ('show_friendly_fire', 0),
    ('show_battle_timer_time', None), ('armor_overlay', 'thickness'), ('armor_overlay', []),
    ('battle_modes', 'file')])
def test_in_place_of_a_wrong_value_the_old_one(settings, path, caplog, name, wrong):
    path.write(json.dumps({'show_friendly_fire': True, name: wrong}))
    settings.load()
    expected = dict(config.DEFAULT_SETTINGS, show_friendly_fire=True)
    expected[name] = config.DEFAULT_SETTINGS[name]
    assert settings.to_dict() == expected
    record, = caplog.records
    assert record.getMessage() == '%s: %s cannot be %r' % (
        path, name, json.loads(json.dumps(wrong)))


def test_a_wrong_group_of_modes_does_not_change_the_others(settings, path, caplog):
    path.write('{"battle_modes": {"random": "file"}}')
    settings.load()
    path.write('{"battle_modes": {"random": "flie", "fun": "off", "new": "file"}}')
    settings.load()
    assert settings.battle_modes == dict(
        config.DEFAULT_SETTINGS['battle_modes'], random='file', fun='off')
    assert len(caplog.records) == 1
