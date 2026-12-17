from __future__ import absolute_import, division, print_function

import pytest
from sagtary_armor_hits_v2 import config
from sagtary_armor_hits_v2.game import battle_modes


@pytest.mark.parametrize('arena_gui_type, group', [
    (1, 'random'), (2, 'training'), (103, 'fun'), (21, 'fun'), (9999, 'other')])
def test_group_of(arena_gui_type, group):
    assert battle_modes.group_of(arena_gui_type) == group


def test_every_group_has_a_default_setting():
    assert set(config.DEFAULT_SETTINGS['battle_modes']) == set(battle_modes.GROUPS)
