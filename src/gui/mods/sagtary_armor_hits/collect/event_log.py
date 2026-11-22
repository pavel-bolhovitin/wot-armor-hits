# -*- coding: utf-8 -*-
"""The event log: the raw data of each call the collector handles, one JSON Lines file per battle, to check the
battle's records against what the client got. On only with the "debug" setting, from the next battle that starts.

One JSON object per line: "event" the hook (a client method, an event), "time" Unix time, "serverTime" the client's
clock of the server, "args" the raw data by the client's names, "entityID" the entity a client method was called on.
A battle's file is opened when the battle starts and closed when the next one starts or the mod stops: the battle
results come after the player left the battle.
"""
import json
import logging
import os
import time

import BigWorld

from gui.mods.sagtary_armor_hits.collect.plain import plain

_logger = logging.getLogger('sagtary.armor_hits')


def _serverTime():
    # The client's clock of the server; None when it has none.
    try:
        return BigWorld.serverTime()
    except Exception:
        return None


class EventLog(object):

    def __init__(self, folder, isOn):
        # isOn(): whether the log is on (the "debug" setting), asked when a battle starts.
        self._folder = folder
        self._isOn = isOn
        self._file = None

    def start(self, battleId, isReplay):
        # The file of a battle that starts, when the log is on.
        self.stop()
        if not self._isOn():
            return
        name = '%s_%s%s.jsonl' % (time.strftime('%Y-%m-%d_%H-%M-%S'), battleId, '_replay' if isReplay else '')
        try:
            if not os.path.isdir(self._folder):
                os.makedirs(self._folder)
            self._file = open(os.path.join(self._folder, name), 'w')
        except (IOError, OSError):
            _logger.exception('events: cannot open %s', name)

    def write(self, event, args, entityID=None):
        # A line of the event with its raw data ({name: value}).
        if self._file is None:
            return
        line = {'event': event, 'time': time.time(), 'serverTime': _serverTime(), 'args': plain(args)}
        if entityID is not None:
            line['entityID'] = entityID
        self._file.write(json.dumps(line, separators=(',', ':'), sort_keys=True))
        self._file.write('\n')
        self._file.flush()

    def stop(self):
        if self._file is None:
            return
        try:
            self._file.close()
        except (IOError, OSError):
            _logger.exception('events: cannot close %s', self._file.name)
        self._file = None
