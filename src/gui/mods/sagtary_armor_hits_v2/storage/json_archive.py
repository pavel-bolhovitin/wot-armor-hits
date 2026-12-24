"""JsonBattleArchive: one JSON file for each battle."""
from __future__ import absolute_import, division, print_function

import json
import os
import re
from collections import OrderedDict

from ..models.battle import Battle
from ..services.interfaces import BattleArchive

# Grows only once a release: .claude/rules/battle-file-format.md.
FORMAT_VERSION = 1
# The name of a battle's file; other files of the folder are not battles.
_FILE_NAME = re.compile(r'^battle_(\d+)\.json$')


def _start_time(battle):
    # One not started comes first.
    return battle.started_at or 0


class JsonBattleArchive(BattleArchive):
    """Writes and reads battle_<arena_unique_id>.json files in a folder."""

    def __init__(self, folder, app_version):
        self._folder = folder
        self._app_version = app_version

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
        # A text path gives the full path as text, the folders in any language.
        return os.path.abspath(path.decode('ascii'))

    def delete_all(self):
        """The battle files of the folder; no folder, nothing to delete."""
        if not os.path.isdir(self._folder):
            return
        for name in os.listdir(self._folder):
            if _FILE_NAME.match(name):
                os.remove(os.path.join(self._folder, name))

    def count(self, except_ids=()):
        return len(self._paths(except_ids))

    def load_newest(self, count, except_ids=()):
        """The files saved last by their time; no folder, no battles. A file of another format
        or a broken one is a ValueError."""
        paths = sorted(self._paths(except_ids), key=os.path.getmtime)
        return sorted((self._read(path) for path in paths[max(0, len(paths) - count):]),
                      key=_start_time)

    def _paths(self, except_ids):
        if not os.path.isdir(self._folder):
            return []
        matches = [_FILE_NAME.match(name) for name in os.listdir(self._folder)]
        return [os.path.join(self._folder, match.group()) for match in matches
                if match and int(match.group(1)) not in except_ids]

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
