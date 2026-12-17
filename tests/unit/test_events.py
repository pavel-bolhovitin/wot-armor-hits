from __future__ import absolute_import, division, print_function

import json

import pytest
from fakes import whole_battle
from sagtary_armor_hits_v2.models.events import EVENTS, AvatarLeft


@pytest.mark.parametrize('event', whole_battle(), ids=lambda event: type(event).__name__)
def test_json_form(event):
    assert type(event).from_dict(json.loads(json.dumps(event.to_dict()))) == event


def test_the_whole_battle_has_every_event():
    assert {type(event).__name__ for event in whole_battle()} == set(EVENTS)


@pytest.mark.parametrize('data', [{'arena_unique_id': 1},
                                  {'arena_unique_id': 1, 'server_time': None, 'more': 2}])
def test_a_missing_or_unknown_field_is_an_error(data):
    with pytest.raises(TypeError):
        AvatarLeft.from_dict(data)
