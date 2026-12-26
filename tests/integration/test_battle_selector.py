# -*- coding: utf-8 -*-
"""The battle selector's presenter on the stubs of the client's caches."""
from __future__ import absolute_import, division, print_function

import pytest
from sagtary_armor_hits_v2.queries.battle_list import BattleListItem
from sagtary_armor_hits_v2.ui.hits_page.battle_selector import (
    BattleSelectorModel, BattleSelectorPresenter)

BATTLE = BattleListItem(3112245891209364, 1245, (5121,), 1765012320.0, 'win')


@pytest.fixture
def selected():
    """The ids the presenter selected, in order."""
    return []


@pytest.fixture
def presenter(client, selected):
    return BattleSelectorPresenter(BattleSelectorModel(), selected.append)


@pytest.fixture
def show(presenter):
    def show(*battles):
        presenter.show(list(battles), 0)
        fields = presenter._model.fields()
        fields['battles'] = [battle.fields() for battle in fields['battles']]
        return fields
    return show


def test_no_battles(show, selected):
    assert show() == {'battles': [], 'selectedId': '', 'emptyTitle': 'No battles yet',
                      'moreText': ''}
    assert selected == [None]


def test_a_vehicle_the_client_does_not_have(show):
    selector = show(BATTLE._replace(vehicle_type_cds=(65281, 5121)),
                    BATTLE._replace(vehicle_type_cds=(65281,)))
    assert [battle['vehicleName'] for battle in selector['battles']] == ['T-34 (+1)', '']


def test_the_newest_battle_is_selected(show, selected):
    selector = show(BATTLE, BATTLE._replace(arena_unique_id=42))
    assert selector['selectedId'] == '3112245891209364'
    assert selected == [3112245891209364]
    assert selector['battles'][0] == {
        'id': '3112245891209364', 'mapName': 'Murovanka',
        'mapImage': 'img://gui/maps/icons/map/small/99_poland.png', 'vehicleName': 'T-34',
        'day': '06.12.2025', 'time': '09:12', 'result': 'win', 'resultText': 'Victory'}


def test_a_battle_not_started_without_a_result(show):
    battle, = show(BATTLE._replace(started_at=None, team_result=None))['battles']
    assert (battle['day'], battle['time'], battle['result'], battle['resultText']) == ('',) * 4


@pytest.mark.parametrize('team_result, text', [('lose', 'Defeat'), ('draw', 'Draw')])
def test_the_result(show, team_result, text):
    battle, = show(BATTLE._replace(team_result=team_result))['battles']
    assert (battle['result'], battle['resultText']) == (team_result, text)


def test_the_first_vehicle_and_how_many_more(show):
    # The second type is a maps training dummy: the name of the vehicle it copies.
    battle, = show(BATTLE._replace(vehicle_type_cds=(1569, 5121, 1297)))['battles']
    assert battle['vehicleName'] == 'T1 Cunningham (+2)'


def test_the_text_without_battles_in_the_clients_language(show, client):
    client.language = 'ru'
    assert show()['emptyTitle'] == u'Боёв пока нет'


def test_a_battle_chosen_in_the_list_is_selected(show, presenter, selected):
    show(BATTLE, BATTLE._replace(arena_unique_id=42))
    presenter.select({'id': '42'})
    assert presenter._model.fields()['selectedId'] == '42'
    assert selected == [3112245891209364, 42]


def test_more_battles_keep_the_selected_one(show, presenter, selected):
    older = BATTLE._replace(arena_unique_id=42)
    show(BATTLE, older)
    presenter.select({'id': '42'})
    presenter.update([BATTLE, older, BATTLE._replace(arena_unique_id=41)], 25)
    fields = presenter._model.fields()
    assert [battle.fields()['id'] for battle in fields['battles']] == [
        '3112245891209364', '42', '41']
    assert (fields['selectedId'], fields['moreText']) == ('42', 'Show More (25)')
    assert selected == [3112245891209364, 42]
