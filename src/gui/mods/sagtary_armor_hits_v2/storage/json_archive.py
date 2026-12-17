"""JsonBattleArchive: one JSON file for each battle."""
from __future__ import absolute_import, division, print_function

import json
import os
from collections import OrderedDict

from ..services.interfaces import BattleArchive

# Grows only once a release: .claude/rules/battle-file-format.md.
FORMAT_VERSION = 1


class JsonBattleArchive(BattleArchive):
    """Writes battle_<arena_unique_id>.json files in a folder."""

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
