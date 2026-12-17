"""Folders, limits and default settings. Paths are relative to the game folder."""
from __future__ import absolute_import, division, print_function

SETTINGS_PATH = 'mods/sagtary_armor_hits_v2/settings.json'
BATTLES_DIR = 'mods/sagtary_armor_hits_v2/battles'
TRACE_DIR = 'logs/sagtary_armor_hits_v2'

# The most battles in memory: a new one over the limit puts the oldest one out.
BATTLES_IN_MEMORY = 50
# The most trace files on disk: a new one over the limit deletes the oldest one.
TRACE_BATTLES_KEPT = 20

DEFAULT_SETTINGS = {
    # Write the trace: every call of the client, event and decision of the mod.
    'debug': False,
    # How the battles of each group of modes (game/battle_modes.py) are kept
    # (services/interfaces.Saving).
    'battle_modes': {
        'random': 'session',
        'competitive': 'session',
        'training': 'session',
        'fun': 'session',
        'other': 'session',
    },
}
