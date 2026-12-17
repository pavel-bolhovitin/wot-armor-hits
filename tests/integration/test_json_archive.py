"""The contract of BattleArchive, on the fake and on the real one; and the real one's file."""
from __future__ import absolute_import, division, print_function

import json

import pytest
from fakes import ARENA, FakeArchive, Mod, avatar_ready, whole_battle
from sagtary_armor_hits_v2.models.battle import Battle
from sagtary_armor_hits_v2.storage.json_archive import JsonBattleArchive


def read_file(folder, arena_unique_id=ARENA):
    return json.loads(folder.join('battle_%d.json' % arena_unique_id).read())


class FileArchive(JsonBattleArchive):
    """The real archive with the fake's load."""

    def __init__(self, folder):
        super(FileArchive, self).__init__(str(folder), '2.0.0')
        self._path = folder

    def load(self, arena_unique_id):
        data = read_file(self._path, arena_unique_id)
        return Battle.from_dict(data)


@pytest.fixture(params=['fake', 'json'])
def archive(request, tmpdir):
    return FakeArchive() if request.param == 'fake' else FileArchive(tmpdir.join('new', 'folder'))


def test_a_saved_battle_is_the_same(archive):
    battle = Mod().handle(*whole_battle())
    archive.save(battle)
    assert archive.load(ARENA) == battle


def test_a_battle_saved_again_takes_the_place_of_the_old_one(archive):
    mod = Mod()
    archive.save(mod.handle(avatar_ready()))
    archive.save(mod.handle(*whole_battle()))
    assert archive.load(ARENA).team_result == 'win'


def test_the_file(tmpdir):
    JsonBattleArchive(str(tmpdir), '2.0.0').save(Mod().handle(*whole_battle()))
    data = read_file(tmpdir)
    assert (data['format_version'], data['app_version']) == (1, '2.0.0')
    assert (data['client_version'], data['client_realm']) == ('v.2.4.2.1 #1011', 'EU')
    assert data['battle']['arena_unique_id'] == ARENA
    assert '\n' not in tmpdir.join('battle_%d.json' % ARENA).read()
