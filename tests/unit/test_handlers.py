from __future__ import absolute_import, division, print_function

import pytest
from fakes import ARENA, Mod, avatar_ready, shot, whole_battle
from sagtary_armor_hits_v2.models.events import AvatarLeft, BattleResultsReceived
from sagtary_armor_hits_v2.services.interfaces import BattleNotFound, Saving

LEFT = AvatarLeft(ARENA, None)
RESULTS = BattleResultsReceived(ARENA, None, 1)


def test_file_is_written_when_the_player_leaves_and_again_with_the_results():
    mod = Mod(Saving.FILE)
    mod.handle(avatar_ready(), LEFT)
    assert mod.archive.load(ARENA).team_result is None
    battle = mod.handle(RESULTS)
    assert mod.archive.load(ARENA) == battle
    assert battle.team_result == 'win'


def test_session_battle_stays_in_memory_only():
    mod = Mod(Saving.SESSION)
    assert mod.handle(avatar_ready(), LEFT, RESULTS).team_result == 'win'
    assert mod.archive.files == {}


def test_off_battle_is_collected_and_goes_when_the_player_leaves():
    mod = Mod(Saving.OFF)
    assert len(mod.handle(avatar_ready(), shot(301.5)).hits) == 1
    assert mod.handle(LEFT) is None
    assert mod.handle(RESULTS) is None
    assert mod.archive.files == {}


@pytest.mark.parametrize('saving', Saving.ALL)
def test_replay_stays_in_memory_and_has_no_file(saving):
    mod = Mod(saving)
    assert mod.handle(avatar_ready(is_replay=True), LEFT) is not None
    assert mod.archive.files == {}


def test_results_of_an_unknown_battle_are_nothing_wrong():
    mod = Mod()
    assert mod.handle(RESULTS) is None
    assert mod.archive.files == {}


@pytest.mark.parametrize('event', [event for event in whole_battle()[1:] if event != RESULTS],
                         ids=lambda event: type(event).__name__)
def test_any_other_event_of_an_unknown_battle_is_an_error(event):
    with pytest.raises(BattleNotFound):
        Mod().handle(event)


def test_the_oldest_battle_is_put_out():
    mod = Mod(limit=2)
    for arena_unique_id in (1, 2, 1, 3):
        mod.handle(avatar_ready(arena_unique_id=arena_unique_id))
    assert [battle.arena_unique_id for battle in mod.repository.all()] == [1, 3]
    with pytest.raises(BattleNotFound):
        mod.repository.remove(2)
