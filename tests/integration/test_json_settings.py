from __future__ import absolute_import, division, print_function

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


@pytest.mark.parametrize('text', [
    '{"debug": true', '{"debug": 1}', '{"show_button_in_mods_menu": "no"}',
    '{"show_friendly_fire": 0}', '{"show_battle_timer_time": 1}',
    '{"battle_modes": {"random": "flie"}}', '{"armor_overlay": "thickness"}'])
def test_a_wrong_file_is_an_error_and_the_old_settings_stay(settings, path, text):
    path.write('{"battle_modes": {"random": "file"}}')
    settings.load()
    path.write(text)
    with pytest.raises(ValueError):
        settings.load()
    assert settings.battle_modes['random'] == 'file'
