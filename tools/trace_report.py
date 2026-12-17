"""What is in traces of the v2 mod, and the checks of step 5 of v2-refactor-plan.md.

    .venv\\Scripts\\python.exe tools\\trace_report.py <trace.jsonl> [<trace.jsonl> ...]
"""
from __future__ import absolute_import, division, print_function

import json
import os
import sys
from collections import Counter


def calibrated_shot_ages(lines):
    """Seconds from the attacker's last calibrated shot to each of its hits, by the snapshots.

    An attacker that made no calibrated shot yet has the time 0.0: its hits are not counted.
    """
    ages = []
    for line in lines:
        if line['name'] != 'ShotDamageShown':
            continue
        for vehicle in line['data']['snapshot']['vehicles']:
            switcher = vehicle['shell_params_switcher']
            is_attacker = vehicle['battle_player_id'] == line['data']['attacker_battle_player_id']
            if is_attacker and switcher and switcher['public_status']:
                last_shot = switcher['public_status']['last_active_shot_timestamp']
                if last_shot:
                    ages.append(round(line['server_time'] - last_shot, 2))
    return ages


def report(path):
    """Print the report of one trace."""
    with open(path) as trace:
        lines = [json.loads(line) for line in trace]
    size = os.path.getsize(path) // 1024
    print('%s: %d lines, %d KB' % (os.path.basename(path), len(lines), size))
    counts = Counter((line['kind'], line['name']) for line in lines)
    for (kind, name), count in sorted(counts.items()):
        print('  %-8s %5d  %s' % (kind, count, name))
    ammo = Counter(len(line['data']['ammo']) for line in lines if line['name'] == 'AmmoChanged')
    print('  check: slots in a change of the ammo {slots: changes}: %s' % dict(ammo))
    ages = calibrated_shot_ages(lines)
    print('  check: seconds since the calibrated shot at its hits: %s' % ages)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for trace_path in sys.argv[1:]:
        report(trace_path)
