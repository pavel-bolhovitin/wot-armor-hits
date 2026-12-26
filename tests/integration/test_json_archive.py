"""The contract of BattleArchive, on the fake and on the real one; and the real one's file."""
from __future__ import absolute_import, division, print_function

import json
import os

import pytest
from fakes import ARENA, FakeArchive, Mod, avatar_ready, whole_battle
from sagtary_armor_hits_v2.game.error_boundary import error_boundary
from sagtary_armor_hits_v2.models import events
from sagtary_armor_hits_v2.models.battle import Battle
from sagtary_armor_hits_v2.storage.json_archive import JsonBattleArchive


def read_file(folder, arena_unique_id=ARENA):
    return json.loads(folder.join('battle_%d.json' % arena_unique_id).read())


class FileArchive(JsonBattleArchive):
    """The real archive with the fake's load; each file saved a second after the one before."""

    def __init__(self, folder):
        super(FileArchive, self).__init__(str(folder), '2.0.0', error_boundary)
        self._path = folder
        self._saved_at = 1765012300

    def save(self, battle):
        saved = super(FileArchive, self).save(battle)
        self._saved_at += 1
        path = str(self._path.join('battle_%d.json' % battle.arena_unique_id))
        os.utime(path, (self._saved_at, self._saved_at))
        return saved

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


def started(arena_unique_id, wall_time):
    """A battle that started at the wall time."""
    return Mod().handle(avatar_ready(arena_unique_id=arena_unique_id), events.ArenaPeriodChanged(
        arena_unique_id, 120.5, 'battle', 1020.0, 900.0, wall_time))


def test_the_newest_files_the_battle_started_first_first(archive):
    for arena_unique_id, wall_time in ((1, 1000.0), (2, 3000.0), (3, 2000.0)):
        archive.save(started(arena_unique_id, wall_time))
    assert [battle.arena_unique_id for battle in archive.load_newest(5)] == [1, 3, 2]
    assert [battle.arena_unique_id for battle in archive.load_newest(2)] == [3, 2]
    archive.save(started(1, 1000.0))
    assert [battle.arena_unique_id for battle in archive.load_newest(2)] == [1, 3]


def test_a_loaded_battle_is_the_same(archive):
    battle = Mod().handle(*whole_battle())
    archive.save(battle)
    assert archive.load_newest(1) == [battle]


def test_the_deleted_battles_are_gone(archive):
    for arena_unique_id in (1, 2):
        archive.save(started(arena_unique_id, 1765000000))
    assert archive.delete_all() is True
    assert archive.load_newest(50) == []


def test_no_folder_no_battles(tmpdir):
    archive = JsonBattleArchive(str(tmpdir.join('none')), '2.0.0', error_boundary)
    assert (archive.load_newest(50), archive.count()) == ([], 0)


def test_the_battles_without_those_of_the_ids(archive):
    for arena_unique_id in (1, 2, 3):
        archive.save(started(arena_unique_id, 1765000000 + arena_unique_id))
    assert (archive.count(), archive.count({3, 9})) == (3, 2)
    battle, = archive.load_newest(1, {3, 9})
    assert battle.arena_unique_id == 2


def test_only_the_battle_files(tmpdir):
    archive = JsonBattleArchive(str(tmpdir), '2.0.0', error_boundary)
    archive.save(Mod().handle(*whole_battle()))
    for name in ('battle_1.json.tmp', 'battles.json', 'notes.txt'):
        tmpdir.join(name).write('{')
    assert [battle.arena_unique_id for battle in archive.load_newest(50)] == [ARENA]


def test_the_save_tells_the_files_full_path(tmpdir, monkeypatch):
    monkeypatch.chdir(tmpdir)
    archive = JsonBattleArchive('battles', '2.0.0', error_boundary)
    path = archive.save(Mod().handle(*whole_battle()))
    assert path == unicode(tmpdir.join('battles', 'battle_%d.json' % ARENA))


def test_the_delete_keeps_the_other_files(tmpdir):
    archive = JsonBattleArchive(str(tmpdir), '2.0.0', error_boundary)
    archive.save(Mod().handle(*whole_battle()))
    tmpdir.join('notes.txt').write('{')
    archive.delete_all()
    assert tmpdir.listdir() == [tmpdir.join('notes.txt')]
    no_folder = JsonBattleArchive(str(tmpdir.join('none')), '2.0.0', error_boundary)
    assert no_folder.delete_all() is True


def add_file(folder, arena_unique_id, saved_at, content='{'):
    path = folder.join('battle_%d.json' % arena_unique_id)
    path.write(content)
    path.setmtime(saved_at)


@pytest.mark.parametrize('content', [
    '{"format_version": 2}', '{"format_version": 1', '', '{}', '[]', '{"format_version": 1}'])
def test_a_file_of_another_format_or_broken_is_passed_over(tmpdir, caplog, content):
    archive = JsonBattleArchive(str(tmpdir), '2.0.0', error_boundary)
    archive.save(Mod().handle(*whole_battle()))
    add_file(tmpdir, 1, 4000000000, content)
    assert archive.count() == 2
    # The next file is read in its place.
    assert [battle.arena_unique_id for battle in archive.load_newest(1)] == [ARENA]
    record, = caplog.records
    assert record.getMessage() == 'read %s failed' % tmpdir.join('battle_1.json')
    # It is not counted and read again, and stays as it was.
    assert (archive.count({ARENA}), archive.load_newest(1, {ARENA})) == (0, [])
    assert len(caplog.records) == 1
    assert tmpdir.join('battle_1.json').read() == content


def test_a_broken_file_saved_again_is_read(tmpdir):
    archive = JsonBattleArchive(str(tmpdir), '2.0.0', error_boundary)
    add_file(tmpdir, ARENA, 4000000000)
    assert archive.load_newest(1) == []
    battle = Mod().handle(*whole_battle())
    archive.save(battle)
    assert archive.load_newest(1) == [battle]


def test_a_file_that_cannot_be_deleted_does_not_stop_the_others(tmpdir, caplog):
    archive = JsonBattleArchive(str(tmpdir), '2.0.0', error_boundary)
    for arena_unique_id in (1, 3):
        add_file(tmpdir, arena_unique_id, 1765000000)
    # os.remove refuses a folder.
    locked = tmpdir.mkdir('battle_2.json')
    assert archive.delete_all() is False
    assert tmpdir.listdir() == [locked]
    assert [record.getMessage() for record in caplog.records] == ['delete %s failed' % locked]
    locked.remove()
    assert archive.delete_all() is True


def test_the_file(tmpdir):
    JsonBattleArchive(str(tmpdir), '2.0.0', error_boundary).save(Mod().handle(*whole_battle()))
    data = read_file(tmpdir)
    assert (data['format_version'], data['app_version']) == (1, '2.0.0')
    assert (data['client_version'], data['client_realm']) == ('v.2.4.2.1 #1011', 'EU')
    assert data['battle']['arena_unique_id'] == ARENA
    assert '\n' not in tmpdir.join('battle_%d.json' % ARENA).read()
