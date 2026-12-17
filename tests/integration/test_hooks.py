from __future__ import absolute_import, division, print_function

import pytest
from sagtary_armor_hits_v2.game.hooks import GameHooks


@pytest.fixture
def entity_class():
    class Entity(object):
        def __init__(self):
            self.calls = []

        def show(self, damage, crits=0):
            self.calls.append('client')
            return damage + crits

    return Entity


def test_the_client_runs_first_and_its_result_is_returned(entity_class):
    def listener(entity, damage, crits=0):
        entity.calls.append((damage, crits))

    GameHooks().listen(entity_class, 'show', listener)
    entity = entity_class()
    assert entity.show(240, crits=2) == 242
    assert entity.calls == ['client', (240, 2)]


def test_an_error_of_the_listener_goes_to_the_log_each_time(entity_class, caplog):
    GameHooks().listen(entity_class, 'show', lambda entity: None)
    entity = entity_class()
    assert [entity.show(240), entity.show(60)] == [240, 60]
    assert [record.getMessage() for record in caplog.records] == ['Entity.show failed'] * 2
    assert caplog.records[0].exc_info[0] is TypeError


def test_an_error_of_the_client_stays_its_own(entity_class):
    heard = []
    GameHooks().listen(entity_class, 'show', lambda *args: heard.append(args))
    with pytest.raises(TypeError):
        entity_class().show()
    assert heard == []


def test_stop_puts_the_method_back(entity_class):
    original = vars(entity_class)['show']
    hooks = GameHooks()
    hooks.listen(entity_class, 'show', lambda *args: None)
    hooks.stop()
    assert vars(entity_class)['show'] is original


def test_stop_keeps_the_hook_of_another_mod(entity_class):
    heard, other_mod = [], []
    hooks = GameHooks()
    hooks.listen(entity_class, 'show', lambda *args: heard.append(args))
    ours = vars(entity_class)['show']

    def other(entity, *args):
        other_mod.append(args)
        return ours(entity, *args)

    entity_class.show = other
    hooks.stop()
    assert entity_class().show(240) == 240
    assert (heard, other_mod) == ([], [(240,)])


def test_a_hook_of_another_mod_that_is_no_function(entity_class):
    entity_class.show = staticmethod(lambda damage: damage * 2)
    heard = []
    GameHooks().listen(entity_class, 'show', lambda entity, damage: heard.append(damage))
    assert entity_class().show(240) == 480
    assert heard == [240]


def test_no_such_method(entity_class):
    with pytest.raises(AttributeError):
        GameHooks().listen(entity_class, 'hide', None)
