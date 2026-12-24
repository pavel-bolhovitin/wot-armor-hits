"""The hits panel's presenter on the stubs of the client's caches."""
from __future__ import absolute_import, division, print_function

import pytest
from fakes import (ALLY, ENEMY, HEAVY, MEDIUM, PLAYERS, RECORDER, SPG, Mod, avatar_ready,
                   player_seen, shot, whole_battle)
from sagtary_armor_hits_v2.ui.hits_page.hits_panel import (HitsPanelModel, HitsPanelPresenter,
                                                           HitsPanelSession)
from sagtary_armor_hits_v2.ui.vehicle_items import ClientVehicleItems


class Settings(object):
    show_battle_timer_time = False
    show_friendly_fire = False


@pytest.fixture
def settings():
    return Settings()


@pytest.fixture
def session():
    return HitsPanelSession()


@pytest.fixture
def chosen():
    """The hits the panel told chosen, in order (HitRow or None)."""
    return []


@pytest.fixture
def panel(client, settings, session, chosen):
    return HitsPanelPresenter(HitsPanelModel(), session, settings, ClientVehicleItems(),
                              chosen.append)


def fields(panel):
    """The panel's model as the page reads it: the items' fields."""
    values = panel._model.fields()
    for name in ('sides', 'results', 'hits'):
        values[name] = [item.fields() for item in values[name]]
    return values


def shown(panel):
    """(side, time) of each hit shown, the index of the chosen one."""
    values = fields(panel)
    return [(hit['side'], hit['time']) for hit in values['hits']], values['selectedHit']


def test_without_a_battle_the_panel_is_hidden(panel):
    panel.show(None)
    values = fields(panel)
    assert (values['isVisible'], values['hits'], values['selectedHit']) == (False, [], -1)
    assert [side['count'] for side in values['sides']] == [0, 0, 0]


def test_the_hits_of_the_battle_in_time_order(panel):
    panel.show(Mod().handle(*whole_battle()))
    values = fields(panel)
    assert (values['isVisible'], values['allHitsLabel'], values['selectedHit']) == (
        True, 'All hits', 0)
    assert values['hasShellModes'] is True
    assert values['hits'][0] == {
        'side': 'received', 'time': '3:01', 'result': 'damage', 'isKill': False,
        'damage': 240, 'hasCrits': False, 'shellText': 'HEAT', 'shellName': 'HEAT',
        'isGoldShell': True, 'shellMode': '', 'isSpgShell': False, 'vehicleClass': 'heavy',
        'vehicleName': 'Tiger I', 'playerName': 'Enemy'}
    assert [(hit['side'], hit['time'], hit['shellText'], hit['shellMode'])
            for hit in values['hits'][1:]] == [
        ('dealt', '3:02', 'HEAT', 'calibrated'), ('received', '3:15', 'HE', ''),
        ('dealt', '3:15', 'HE', 'standard')]


def test_the_filters_lines(panel):
    panel.show(Mod().handle(*whole_battle()))
    values = fields(panel)
    assert values['sides'] == [
        {'id': '', 'label': 'All', 'count': 4, 'isOn': True},
        {'id': 'received', 'label': 'On me', 'count': 2, 'isOn': False},
        {'id': 'dealt', 'label': 'By me', 'count': 2, 'isOn': False}]
    assert [(result['id'], result['label'], result['count']) for result in values['results']] == [
        ('', 'All', 4), ('damage', 'Damage', 4), ('blocked', 'Blocked', 0),
        ('ricochet', 'Ricochet', 0), ('no_damage', 'No damage', 0)]


def test_a_filter_kept_for_the_session(panel, client, settings, session):
    panel.show(Mod().handle(*whole_battle()))
    panel.filter_side({'id': 'dealt'})
    assert shown(panel) == ([('dealt', '3:02'), ('dealt', '3:15')], 0)
    values = fields(panel)
    assert [side['isOn'] for side in values['sides']] == [False, False, True]
    assert [result['count'] for result in values['results']] == [2, 2, 0, 0, 0]
    panel.filter_result({'id': 'blocked'})
    assert shown(panel) == ([], -1)
    again = HitsPanelPresenter(HitsPanelModel(), session, settings, ClientVehicleItems(),
                               lambda row: None)
    again.show(Mod().handle(*whole_battle()))
    assert shown(again) == ([], -1)
    again.filter_result({'id': ''})
    assert shown(again) == ([('dealt', '3:02'), ('dealt', '3:15')], 0)


def test_a_hit_chosen_and_the_steps(panel):
    panel.show(Mod().handle(*whole_battle()))
    panel.choose({'index': 2})
    assert shown(panel)[1] == 2
    panel.step({'delta': 1})
    assert shown(panel)[1] == 3
    panel.step({'delta': 1})
    assert shown(panel)[1] == 0
    panel.step({'delta': -1})
    assert shown(panel)[1] == 3


def test_the_chosen_hit_told_each_time(panel, chosen):
    panel.show(None)
    panel.show(Mod().handle(*whole_battle()))
    panel.choose({'index': 1})
    panel.filter_result({'id': 'blocked'})
    assert [None if row is None else (row.side, row.target_vehicle_descriptor)
            for row in chosen] == [None, ('received', HEAVY), ('dealt', MEDIUM), None]


def test_the_chosen_hit_stays_while_the_filter_shows_it(panel):
    panel.show(Mod().handle(*whole_battle()))
    panel.choose({'index': 3})
    panel.filter_side({'id': 'dealt'})
    assert shown(panel)[1] == 1
    panel.filter_side({'id': ''})
    assert shown(panel)[1] == 3
    panel.filter_side({'id': 'received'})
    assert shown(panel)[1] == 0


def test_the_friendly_fire_by_the_setting(panel, settings):
    players = PLAYERS + (player_seen(RECORDER + 100, SPG, 'Artillery', team=2),)
    battle = Mod().handle(avatar_ready(players=players), shot(150.0, ALLY, RECORDER, damage=0),
                          shot(151.0, attacker=RECORDER + 100, damage=30))
    panel.show(battle)
    panel.choose({'index': 0})
    hit, = fields(panel)['hits']
    assert (hit['isSpgShell'], hit['vehicleClass'], hit['time']) == (True, 'art', '')
    settings.show_friendly_fire = True
    panel.show_settings()
    values = fields(panel)
    assert [each['playerName'] for each in values['hits']] == ['Ally', 'Artillery']
    assert (values['selectedHit'], values['hits'][0]['result']) == (0, 'no_damage')


def test_the_time_of_the_battle_timer_by_the_setting(panel, settings):
    panel.show(Mod().handle(*whole_battle()))
    settings.show_battle_timer_time = True
    panel.show_settings()
    assert [hit['time'] for hit in fields(panel)['hits']] == ['11:58', '11:57', '11:45', '11:45']


def test_a_hit_of_a_player_not_known(panel):
    unknown = player_seen(ENEMY, None, '')
    battle = Mod().handle(avatar_ready(players=PLAYERS[:1]), shot(150.0, players=(unknown,)))
    panel.show(battle)
    hit, = fields(panel)['hits']
    assert (hit['vehicleName'], hit['vehicleClass'], hit['playerName']) == ('', '', '')
