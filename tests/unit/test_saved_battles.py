"""services.saved_battles: the battles of the earlier sessions, at the start and more of them."""
from __future__ import absolute_import, division, print_function

import logging

from fakes import FakeArchive, Mod, avatar_ready
from sagtary_armor_hits_v2.services.saved_battles import BattleFiles, load_saved_battles
from sagtary_armor_hits_v2.storage.memory_repository import InMemoryBattleRepository


def test_the_newest_battles_in_memory(caplog):
    archive = FakeArchive()
    for arena_unique_id in (1, 2, 3):
        archive.save(Mod().handle(avatar_ready(arena_unique_id=arena_unique_id)))
    repository = InMemoryBattleRepository(5)
    caplog.set_level(logging.DEBUG)
    load_saved_battles(repository, archive, 2, logging.getLogger('tests.decisions'))
    assert [battle.arena_unique_id for battle in repository.all()] == [2, 3]
    record, = caplog.records
    assert (record.getMessage(), record.data) == ('battles_loaded', {'arena_unique_ids': [2, 3]})


def test_more_battles_from_the_files():
    archive = FakeArchive()
    for arena_unique_id in range(1, 7):
        archive.save(Mod().handle(avatar_ready(arena_unique_id=arena_unique_id)))
    repository = InMemoryBattleRepository(2)
    for battle in archive.load_newest(2):
        repository.add(battle)
    files = BattleFiles(repository, archive, 3)

    def ids():
        return [battle.arena_unique_id for battle in repository.all()]

    assert (ids(), files.count_more()) == ([5, 6], 3)
    files.load_more()
    assert (ids(), files.count_more()) == ([2, 3, 4, 5, 6], 1)
    # Memory has room for 5 now: a new battle puts only the oldest one out, still on disk.
    repository.add(Mod().handle(avatar_ready(arena_unique_id=7)))
    assert (ids(), files.count_more()) == ([3, 4, 5, 6, 7], 2)
    files.load_more()
    assert (ids(), files.count_more()) == ([1, 2, 3, 4, 5, 6, 7], 0)
