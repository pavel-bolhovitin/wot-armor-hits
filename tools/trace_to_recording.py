"""Make a recording for tests/battles/ from the trace of a battle.

    .venv\\Scripts\\python.exe tools\\trace_to_recording.py <trace.jsonl> <name>

The name is <date>_<what>, without a folder. Look the .expected.json over before you commit it.
"""
from __future__ import absolute_import, division, print_function

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, 'tests'), os.path.join(ROOT, 'src', 'gui', 'mods')]

import client_stubs  # noqa: E402 (needs the path above)

client_stubs.install()

from battle_recordings import FOLDER, play, write_events, write_expected  # noqa: E402
from sagtary_armor_hits_v2.models.events import EVENTS, AvatarReady  # noqa: E402


def battle_events(trace_path):
    """The events of the trace's battle; results of another battle can be in the file too."""
    with open(trace_path) as trace:
        lines = [json.loads(line) for line in trace]
    events = [EVENTS[line['name']].from_dict(line['data'])
              for line in lines if line['kind'] == 'event']
    started, = [event for event in events if isinstance(event, AvatarReady)]
    return [event for event in events if event.arena_unique_id == started.arena_unique_id]


def main(trace_path, name):
    """Write the two files of the recording."""
    if not os.path.isdir(FOLDER):
        os.makedirs(FOLDER)
    events, path = battle_events(trace_path), os.path.join(FOLDER, name)
    write_events(path, events)
    write_expected(path, play(events))
    print('%d events: %s.events.jsonl, .expected.json' % (len(events), path))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
