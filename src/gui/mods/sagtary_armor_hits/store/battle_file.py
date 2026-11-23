# -*- coding: utf-8 -*-
"""A battle written to its JSON file, minified:
    {
      "formatVersion": FORMAT_VERSION,  # the format of the file
      "appVersion": "1.4.0",            # the version of the mod that wrote the file
      "battle": {...},                  # battle.Battle
      "players": [...],                 # players.py
      "vehicles": [...],                # vehicles.py
      "hits": [...],                    # hits.py
      "tracers": [...]                  # tracers.py
    }
the battle and its arrays as battle.Battle has them.

BattleFiles keeps one file per battle in its folder, named by the battle's arenaUniqueID (FILE_NAME): a battle written
again (its results came after the player left it, a reconnect to it) writes over its own file. The id is the
client's, a number, so the file is always in the folder.
"""
import json
import os
from collections import OrderedDict

# The format of the battle files; it grows only once a release (.claude/rules/battle-file-format.md).
FORMAT_VERSION = 1
FILE_NAME = 'battle_%s.json'


class BattleFileError(Exception):
    pass


class BattleFiles(object):

    def __init__(self, folder, appVersion):
        self._folder = folder
        self._appVersion = appVersion

    def write(self, battle):
        # Writes the battle (battle.Battle) to its file; the file's path.
        path = os.path.join(self._folder, FILE_NAME % battle.arenaUniqueID)
        content = OrderedDict((('formatVersion', FORMAT_VERSION), ('appVersion', self._appVersion)))
        content.update(battle.toDict())
        try:
            if not os.path.isdir(self._folder):
                os.makedirs(self._folder)
            # ASCII only: json escapes the other characters.
            text = json.dumps(content, separators=(',', ':'))
            with open(path, 'wb') as f:
                f.write(text)
        except (IOError, OSError, TypeError, ValueError) as error:
            raise BattleFileError('cannot write %s: %s' % (path, error))
        return path
