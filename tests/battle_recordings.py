"""Recordings of real battles, two files for each.

<date>_<what>.events.jsonl has the events of one battle from a trace, <date>_<what>.expected.json
the battle they make, looked over once by a person.
"""
from __future__ import absolute_import, division, print_function

import glob
import io
import json
import os

from fakes import Mod
from sagtary_armor_hits_v2.models.events import EVENTS

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'battles', 'recordings')
EVENTS_SUFFIX = '.events.jsonl'
EXPECTED_SUFFIX = '.expected.json'


def recordings():
    """The paths of the recordings, without the suffixes."""
    paths = glob.glob(os.path.join(FOLDER, '*' + EVENTS_SUFFIX))
    return sorted(path[:-len(EVENTS_SUFFIX)] for path in paths)


def read_events(path):
    """The events of a recording."""
    with open(path + EVENTS_SUFFIX) as events_file:
        lines = [json.loads(line) for line in events_file]
    return [EVENTS[line['name']].from_dict(line['data']) for line in lines]


def write_events(path, events):
    """Write a recording, a line for each event."""
    with open(path + EVENTS_SUFFIX, 'wb') as events_file:
        for event in events:
            line = {'name': type(event).__name__, 'data': event.to_dict()}
            events_file.write(json.dumps(line, sort_keys=True, separators=(',', ':')) + '\n')


def play(events):
    """The battle the events make, as JSON data without the versions of its file."""
    return json.loads(json.dumps(Mod().handle(*events).to_dict()))


def read_expected(path):
    """The battle the recording has to make."""
    with open(path + EXPECTED_SUFFIX) as expected_file:
        return json.load(expected_file)


def write_expected(path, battle):
    """Write the battle the recording has to make, for a person to read and for git diff."""
    text = json.dumps(battle, indent=1, sort_keys=True, ensure_ascii=False, separators=(',', ': '))
    with io.open(path + EXPECTED_SUFFIX, 'w', encoding='utf-8', newline='\n') as expected_file:
        expected_file.write(text + u'\n')
