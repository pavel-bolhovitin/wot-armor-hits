from __future__ import absolute_import, division, print_function

import json
import logging

import pytest
from sagtary_armor_hits_v2.storage.trace import BattleTraceHandler


@pytest.fixture
def folder(tmpdir):
    return tmpdir.join('logs', 'mod')


@pytest.fixture
def handler(folder):
    handler = BattleTraceHandler(str(folder), files_kept=3)
    yield handler
    handler.close()


@pytest.fixture
def logger(handler):
    logger = logging.getLogger('tests.trace.event')
    logger.propagate = False
    logger.setLevel(logging.DEBUG)
    logger.addHandler(handler)
    yield logger
    logger.removeHandler(handler)


def test_a_line_is_on_disk_at_once(handler, logger, folder):
    handler.open_file('battle', 42)
    logger.debug('AvatarLeft', extra={'server_time': 1.5, 'data': {'a': [1]}})
    trace_file, = folder.listdir()
    assert trace_file.basename.startswith('trace_')
    assert trace_file.basename.endswith('_battle_42.jsonl')
    line = json.loads(trace_file.read())
    assert 0 <= line.pop('time') < 5
    assert line == {'server_time': 1.5, 'level': 'DEBUG', 'kind': 'event', 'name': 'AvatarLeft',
                    'data': {'a': [1]}}


def test_each_file_has_its_own_lines(handler, logger, folder):
    for number in (1, 2):
        handler.open_file('battle', number)
        logger.debug('line %d', number, extra={'server_time': None, 'data': {}})
    names = [json.loads(trace_file.read())['name'] for trace_file in sorted(folder.listdir())]
    assert names == ['line 1', 'line 2']


def test_only_the_newest_files_stay(handler, folder):
    folder.ensure('notes.txt')
    for number in range(5):
        handler.open_file('battle', number)
    names = sorted(trace_file.basename for trace_file in folder.listdir())
    assert names[0] == 'notes.txt'
    assert [name.rpartition('_')[2] for name in names[1:]] == ['2.jsonl', '3.jsonl', '4.jsonl']
