"""Folders, limits and default settings. Paths are relative to the game folder."""
from __future__ import absolute_import, division, print_function

SETTINGS_PATH = 'mods/sagtary_armor_hits_v2/settings.json'
BATTLES_DIR = 'mods/sagtary_armor_hits_v2/battles'
TRACE_DIR = 'logs/sagtary_armor_hits_v2'

# The most battles in memory at the start: a new one over the limit puts the oldest one out.
BATTLES_IN_MEMORY = 50
# How many more the battle list's button lets in and reads from the files, until the game closes.
MORE_BATTLES = 25
# The most trace files on disk: a new one over the limit deletes the oldest one.
TRACE_BATTLES_KEPT = 20

DEFAULT_SETTINGS = {
    # The time of a hit in the hits list: what the battle timer showed, the time left; off: the
    # time since the battle began.
    'show_battle_timer_time': False,
    # Write the trace: every call of the client, event and decision of the mod.
    'debug': False,
    # The button that opens the page: an entry of the mods list of ModsList API when it is
    # installed; else, or when this is off, a button in the hangar footer (ui/lobby_button.py).
    'show_button_in_mods_menu': True,
    # Show the friendly fire in the hits list: the hits of a player on its own team without
    # damage.
    'show_friendly_fire': False,
    # How the battles of each group of modes (game/battle_modes.py) are kept
    # (services/interfaces.Saving).
    'battle_modes': {
        'random': 'session',
        'competitive': 'session',
        'training': 'session',
        'fun': 'session',
        'other': 'session',
    },
    # The armor overlay chosen on the page (services/interfaces.Overlay), not in the settings menu.
    'armor_overlay': 'penetration',
}
