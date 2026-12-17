"""The trace: log records as JSON Lines, a file for the start of the game and for each battle.

A record is made with logger.debug(name, extra={'server_time': ..., 'data': ...}).
"""
from __future__ import absolute_import, division, print_function

import json
import logging
import os
import time
from collections import OrderedDict


class JsonFormatter(logging.Formatter):
    """A log record as one JSON object."""

    def __init__(self, started_at):
        """Take the Unix time the file was started at: "time" of a line is counted from it."""
        super(JsonFormatter, self).__init__()
        self._started_at = started_at

    def format(self, record):
        return json.dumps(OrderedDict((
            ('time', round(record.created - self._started_at, 4)),
            ('server_time', record.server_time),
            ('level', record.levelname),
            ('kind', record.name.rpartition('.')[2]),
            ('name', record.getMessage()),
            ('data', record.data),
        )), separators=(',', ':'))


class BattleTraceHandler(logging.Handler):
    """Writes each record at once to the file opened last; keeps the newest files only."""

    def __init__(self, folder, files_kept):
        super(BattleTraceHandler, self).__init__()
        self._folder = folder
        self._files_kept = files_kept
        self._file = None
        self._count = 0

    def open_file(self, kind, arena_unique_id=None):
        """Start a new file: kind is "start" or "battle"."""
        self.close_file()
        started_at = time.time()
        self._count += 1
        name = 'trace_%s_%03d_%s' % (
            time.strftime('%Y-%m-%d_%H-%M-%S', time.localtime(started_at)), self._count, kind)
        if arena_unique_id is not None:
            name += '_%d' % arena_unique_id
        if not os.path.isdir(self._folder):
            os.makedirs(self._folder)
        self._file = open(os.path.join(self._folder, name + '.jsonl'), 'wb')
        self.setFormatter(JsonFormatter(started_at))
        self._delete_old_files()

    def _delete_old_files(self):
        # The names start with the date, so the order of the names is the order of time.
        names = sorted(name for name in os.listdir(self._folder)
                       if name.startswith('trace_') and name.endswith('.jsonl'))
        for name in names[:-self._files_kept]:
            os.remove(os.path.join(self._folder, name))

    def close_file(self):
        """Close the file, if one is open."""
        if self._file is not None:
            self._file.close()
            self._file = None

    def emit(self, record):
        self._file.write(self.format(record) + '\n')
        self._file.flush()

    def close(self):
        self.close_file()
        super(BattleTraceHandler, self).close()
