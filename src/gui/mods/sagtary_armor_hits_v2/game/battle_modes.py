"""The client's battle types (constants.ARENA_GUI_TYPE) in groups by how much skill they ask for.

- random: battles by the usual rules;
- competitive: rated and team battles;
- training: not real battles;
- fun: farm and event modes, where skill matters little;
- other: every type of no group: the special battle, and the modes a client update adds.

The lists hold every type of the WG clients (EU, NA, ASIA) since 2021, also the events gone from
the current client: an event comes back under its old name.
"""
from __future__ import absolute_import, division, print_function

from constants import ARENA_GUI_TYPE

RANDOM = 'random'
COMPETITIVE = 'competitive'
TRAINING = 'training'
FUN = 'fun'
OTHER = 'other'
GROUPS = (RANDOM, COMPETITIVE, TRAINING, FUN, OTHER)

_TYPE_NAMES = {
    RANDOM: ('RANDOM', 'EPIC_RANDOM', 'MAPBOX'),
    COMPETITIVE: ('RANKED', 'COMP7', 'TOURNAMENT_COMP7', 'COMP7_LIGHT', 'CYBERSPORT', 'SORTIE_2',
                  'FORT_BATTLE_2'),
    TRAINING: ('TRAINING', 'EPIC_RANDOM_TRAINING', 'EPIC_TRAINING', 'TRAINING_COMP7',
               'MAPS_TRAINING', 'RTS_TRAINING', 'RTS_BOOTCAMP', 'STORY_MODE_ONBOARDING'),
    FUN: ('EPIC_BATTLE', 'BATTLE_ROYALE', 'FUN_RANDOM', 'EVENT_BATTLES', 'WINBACK', 'RTS',
          'STORY_MODE_REGULAR', 'FALLOUT', 'FALLOUT_CLASSIC', 'FALLOUT_MULTITEAM', 'HALLOWEEN',
          'HALLOWEEN_DEFENCE', 'LAST_STAND', 'FORT_RUSH', 'GRINCH', 'LUNAR_POSSESSION',
          'COSMIC_EVENT', 'WHITE_TIGER', 'FALL_TANKS'),
}


def group_of(arena_gui_type):
    """Return the group of the battle type.

    The types are looked up by name at each call: the game modes add theirs to ARENA_GUI_TYPE while
    the client starts, after the mod is imported, and their numbers change.
    """
    for group, names in _TYPE_NAMES.items():
        if arena_gui_type in [getattr(ARENA_GUI_TYPE, name, None) for name in names]:
            return group
    return OTHER
