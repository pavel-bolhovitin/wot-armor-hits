"""What is in traces of the v2 mod, and the checks of step 5 of v2-refactor-plan.md.

    .venv\\Scripts\\python.exe tools\\trace_report.py <trace.jsonl> [<trace.jsonl> ...]
"""
from __future__ import absolute_import, division, print_function

import json
import os
import sys
from collections import Counter

# The method of PlayerAvatar and the method of the component that calls it.
FORWARDED = (
    ('PlayerAvatar.onBattleEvents', 'OwnVehicleBase.onBattleEvents'),
    ('PlayerAvatar.showOwnVehicleHitDirection', 'OwnVehicleBase.showOwnVehicleHitDirection'),
    ('PlayerAvatar.updateVehicleAmmo', 'OwnVehicleBase.update_vehicleAmmoList'),
    ('PlayerAvatar.showVehicleDamageInfo', 'OwnVehicleBase.update_vehicleDamageInfoList'),
)


def not_forwarded(calls, avatar_method, component_method):
    """Count the calls of PlayerAvatar's method that did not come from the component.

    The trace has a call when it ends: the avatar's calls stand right before the component's one.
    """
    count = waiting = 0
    for name in calls:
        if name == avatar_method:
            waiting += 1
        elif name == component_method:
            waiting = 0
        elif waiting:
            count, waiting = count + waiting, 0
    return count + waiting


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
    calls = [line['name'] for line in lines if line['kind'] == 'game']
    for avatar_method, component_method in FORWARDED:
        print('  check: %s past the component: %d' % (
            avatar_method, not_forwarded(calls, avatar_method, component_method)))
    ammo = Counter(len(line['data']['ammo']) for line in lines if line['name'] == 'AmmoChanged')
    print('  check: slots in a change of the ammo {slots: changes}: %s' % dict(ammo))
    ages = calibrated_shot_ages(lines)
    print('  check: seconds since the calibrated shot at its hits: %s' % ages)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for trace_path in sys.argv[1:]:
        report(trace_path)
