"""services.saved_battles: the battles of the earlier sessions at the start."""
from __future__ import absolute_import, division, print_function

import logging

from fakes import FakeArchive, Mod, avatar_ready
from sagtary_armor_hits_v2.services.saved_battles import load_saved_battles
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
