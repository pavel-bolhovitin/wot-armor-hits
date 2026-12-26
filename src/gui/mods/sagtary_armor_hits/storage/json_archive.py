"""JsonBattleArchive: one JSON file for each battle."""
from __future__ import absolute_import, division, print_function

import json
import os
import re
from collections import OrderedDict

from ..models.battle import Battle
from ..services.interfaces import BattleArchive

# Grows only once a release: .claude/rules/battle-file-format.md.
FORMAT_VERSION = 5
# The name of a battle's file; other files of the folder are not battles.
_FILE_NAME = re.compile(r'^battle_(\d+)\.json$')


def _start_time(battle):
    # One not started comes first.
    return battle.started_at or 0


class JsonBattleArchive(BattleArchive):
    """Writes and reads battle_<arena_unique_id>.json files in a folder.

    guard(name, callback): returns the callback with its errors caught, None then
    (game.error_boundary): one bad file does not stop the others.
    """

    def __init__(self, folder, app_version, guard):
        self._folder = folder
        self._app_version = app_version
        self._guard = guard
        # The arena_unique_ids of the files that could not be read: they are left out until the
        # game closes.
        self._unreadable = set()

    def save(self, battle):
        content = OrderedDict()
        content['format_version'] = FORMAT_VERSION
        content['app_version'] = self._app_version
        content.update(battle.to_dict())
        text = json.dumps(content, separators=(',', ':'))
        if not os.path.isdir(self._folder):
            os.makedirs(self._folder)
        path = os.path.join(self._folder, 'battle_%d.json' % battle.arena_unique_id)
        with open(path, 'wb') as battle_file:
            battle_file.write(text)
        self._unreadable.discard(battle.arena_unique_id)
        # A text path gives the full path as text, the folders in any language.
        return os.path.abspath(path.decode('ascii'))

    def delete_all(self):
        """The battle files of the folder, those that cannot be read too; no folder, nothing to
        delete."""
        for path in self._files().values():
            self._guard('delete %s' % path, os.remove)(path)
        return not self._files()

    def count(self, except_ids=()):
        return len(self._readable(except_ids))

    def load_newest(self, count, except_ids=()):
        """The files saved last by their time; no folder, no battles. A file of another format
        or a broken one is passed over, the next one is read in its place."""
        files = self._readable(except_ids)
        battles = []
        for arena_unique_id in sorted(
                files, key=lambda file_id: os.path.getmtime(files[file_id]), reverse=True):
            if len(battles) == count:
                break
            path = files[arena_unique_id]
            battle = self._guard('read %s' % path, self._read)(path)
            if battle is None:
                self._unreadable.add(arena_unique_id)
            else:
                battles.append(battle)
        return sorted(reversed(battles), key=_start_time)

    def _readable(self, except_ids):
        # The files without those of the ids and those that could not be read.
        return {arena_unique_id: path for arena_unique_id, path in self._files().items()
                if arena_unique_id not in except_ids and arena_unique_id not in self._unreadable}

    def _files(self):
        # {arena_unique_id: path} of the battle files.
        if not os.path.isdir(self._folder):
            return {}
        matches = [_FILE_NAME.match(name) for name in os.listdir(self._folder)]
        return {int(match.group(1)): os.path.join(self._folder, match.group())
                for match in matches if match}

    @staticmethod
    def _read(path):
        with open(path, 'rb') as battle_file:
            data = json.load(battle_file)
        format_version = data.pop('format_version')
        if format_version != FORMAT_VERSION:
            raise ValueError('%s: format_version is %r, not %d' % (
                path, format_version, FORMAT_VERSION))
        del data['app_version']
        return Battle.from_dict(data)
